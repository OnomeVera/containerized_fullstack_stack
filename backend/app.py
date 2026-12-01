import os
import time
import logging
from functools import wraps

import psycopg
from flask import Flask, jsonify, request
from flask_cors import CORS
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

DATABASE_URL = os.environ["DATABASE_URL"]
APP_ENV = os.getenv("APP_ENV", "production")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("fullstack-api")

REQUEST_COUNT = Counter(
    "http_requests_total", "Total HTTP requests", ["method", "endpoint", "status"]
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds", "HTTP request latency", ["method", "endpoint"]
)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "local-development-only")
CORS(app, resources={r"/api/*": {"origins": "*"}})


def get_connection():
    return psycopg.connect(DATABASE_URL, connect_timeout=5)


def initialize_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id SERIAL PRIMARY KEY,
                title VARCHAR(200) NOT NULL,
                completed BOOLEAN NOT NULL DEFAULT FALSE,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)


@app.before_request
def start_timer():
    request._started_at = time.perf_counter()


@app.after_request
def record_metrics(response):
    endpoint = request.endpoint or "unknown"
    elapsed = time.perf_counter() - getattr(request, "_started_at", time.perf_counter())
    REQUEST_COUNT.labels(request.method, endpoint, str(response.status_code)).inc()
    REQUEST_LATENCY.labels(request.method, endpoint).observe(elapsed)
    return response


@app.get("/health")
def health():
    return jsonify(status="ok", service="api")


@app.get("/ready")
def ready():
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1")
        return jsonify(status="ready", database="connected"), 200
    except Exception:
        logger.exception("Readiness check failed")
        return jsonify(status="not_ready", database="unavailable"), 503


@app.get("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


@app.get("/api/tasks")
def list_tasks():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, title, completed, created_at FROM tasks ORDER BY id DESC"
        ).fetchall()
    return jsonify([
        {"id": row[0], "title": row[1], "completed": row[2],
         "created_at": row[3].isoformat()}
        for row in rows
    ])


@app.post("/api/tasks")
def create_task():
    data = request.get_json(silent=True) or {}
    title = data.get("title", "").strip()
    if not title or len(title) > 200:
        return jsonify(error="Title must contain 1–200 characters"), 400
    with get_connection() as conn:
        row = conn.execute(
            "INSERT INTO tasks (title) VALUES (%s) RETURNING id, title, completed, created_at",
            (title,),
        ).fetchone()
    logger.info("Created task id=%s", row[0])
    return jsonify(id=row[0], title=row[1], completed=row[2],
                   created_at=row[3].isoformat()), 201


@app.patch("/api/tasks/<int:task_id>")
def update_task(task_id):
    data = request.get_json(silent=True) or {}
    allowed = {"title", "completed"}
    if not data or not set(data).issubset(allowed):
        return jsonify(error="Provide title and/or completed"), 400
    assignments, values = [], []
    if "title" in data:
        title = str(data["title"]).strip()
        if not title or len(title) > 200:
            return jsonify(error="Title must contain 1–200 characters"), 400
        assignments.append("title = %s")
        values.append(title)
    if "completed" in data:
        if not isinstance(data["completed"], bool):
            return jsonify(error="completed must be a boolean"), 400
        assignments.append("completed = %s")
        values.append(data["completed"])
    values.append(task_id)
    with get_connection() as conn:
        row = conn.execute(
            f"UPDATE tasks SET {', '.join(assignments)} WHERE id = %s "
            "RETURNING id, title, completed, created_at",
            values,
        ).fetchone()
    if row is None:
        return jsonify(error="Task not found"), 404
    return jsonify(id=row[0], title=row[1], completed=row[2],
                   created_at=row[3].isoformat())


@app.delete("/api/tasks/<int:task_id>")
def delete_task(task_id):
    with get_connection() as conn:
        result = conn.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
    if result.rowcount == 0:
        return jsonify(error="Task not found"), 404
    return jsonify(message="Task deleted")


if __name__ == "__main__":
    initialize_database()
    app.run(host="0.0.0.0", port=5000)
