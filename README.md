# Containerized Full-Stack Application

A production-oriented starter stack featuring a Flask REST API, React frontend, PostgreSQL, Docker Compose, Prometheus, Grafana, Loki, and Promtail.

## Architecture

```text
Browser
  |
  v
Nginx (React static build + /api reverse proxy)
  |
  v
Flask API ---- PostgreSQL
  |
  +---- /metrics ---- Prometheus ---- Grafana

Docker container logs ---- Promtail ---- Loki ---- Grafana
```

Services:
- `frontend`: React/Vite build served by Nginx; proxies `/api` to Flask.
- `api`: Flask REST API with PostgreSQL access, health endpoints and Prometheus metrics.
- `db`: PostgreSQL with a persistent named volume.
- `prometheus`: scrapes API metrics.
- `grafana`: dashboards and data-source provisioning.
- `loki` and `promtail`: centralized container logs.

## Prerequisites

- Docker Desktop (Windows/macOS) or Docker Engine + Compose plugin (Linux)
- Git
- A browser

Verify installation:

```bash
docker --version
docker compose version
```

## Quick start: development

1. Copy the environment template:

   ```bash
   cp .env.example .env
   ```

   On PowerShell:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Change `POSTGRES_PASSWORD` and `SECRET_KEY` in `.env`.
3. Start the development stack:

   ```bash
   docker compose -f compose.yaml -f compose.dev.yaml up --build
   ```

4. Open:
   - App: http://localhost:5173
   - API health: http://localhost:5000/health
   - API readiness: http://localhost:5000/ready
   - Prometheus: http://localhost:9090
   - Grafana: http://localhost:3000 (credentials from `.env`; defaults are `admin` / `change-me`)

The development frontend runs Vite with hot reload. The API source is bind-mounted into its container.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Liveness check |
| GET | `/ready` | Database readiness check |
| GET | `/metrics` | Prometheus metrics |
| GET | `/api/tasks` | List tasks |
| POST | `/api/tasks` | Create task |
| PATCH | `/api/tasks/<id>` | Update task title/completion |
| DELETE | `/api/tasks/<id>` | Delete task |

Example:

```bash
curl http://localhost:5000/api/tasks
curl -X POST http://localhost:5000/api/tasks \
  -H "Content-Type: application/json" \
  -d '{"title":"Deploy the application"}'
```

PowerShell users can use `curl.exe` or `Invoke-RestMethod`.

## Environment variants

### Development

```bash
docker compose -f compose.yaml -f compose.dev.yaml up --build
```

- Vite development server on port 5173
- Flask development server with source bind mount
- Debug-friendly logs
- Persistent PostgreSQL data

### Staging

1. Set strong staging values in `.env.staging` (copy `.env.example` and edit).
2. Build and start:

```bash
docker compose --env-file .env.staging -f compose.yaml -f compose.staging.yaml up -d --build
```

The staging variant uses the production-style frontend build and Gunicorn API, with a separate Compose project name and database volume.

### Production

1. Create a production environment file outside version control:

```bash
cp .env.example .env.production
```

2. Set unique, strong values for `POSTGRES_PASSWORD`, `SECRET_KEY`, and Grafana credentials. Set `APP_ENV=production`.
3. Restrict published ports and configure TLS at a trusted reverse proxy/load balancer.
4. Build and start:

```bash
docker compose --env-file .env.production -f compose.yaml -f compose.production.yaml -p fullstack-prod up -d --build
```

Production notes:
- Do not commit `.env.production`.
- Do not expose PostgreSQL, Prometheus, Loki, or Grafana directly to the public internet.
- Put Nginx behind a TLS-enabled ingress/reverse proxy.
- Use managed secrets, backups, image scanning, and a controlled image promotion process.
- The included Grafana default credentials are for local evaluation only; change them.
- For a real production deployment, pin images by digest and review/update base images regularly.

## Useful operations

```bash
# List services
docker compose ps

# Follow logs
docker compose logs -f api
docker compose logs -f frontend

# Check health/status
docker compose ps

# Restart one service
docker compose restart api

# Rebuild after code or dependency changes
docker compose -f compose.yaml -f compose.dev.yaml up --build -d

# Stop containers (keeps database volume)
docker compose -f compose.yaml -f compose.dev.yaml down

# Stop and DELETE database data (destructive)
docker compose -f compose.yaml -f compose.dev.yaml down -v
```

For staging/production, use the same `--env-file`, Compose files, and `-p` project name used to start the stack.

## Database persistence and backups

PostgreSQL data is stored in the named Docker volume `postgres_data` (Compose project scoped). Removing containers does not remove this volume. `down -v` deletes it.

Create a logical backup:

```bash
docker compose exec -T db pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" > backup.sql
```

PowerShell:

```powershell
docker compose exec -T db pg_dump -U postgres fullstack_app | Out-File -Encoding utf8 backup.sql
```

Restore into an existing database:

```bash
cat backup.sql | docker compose exec -T db psql -U "$POSTGRES_USER" "$POSTGRES_DB"
```

Test backups and restores before relying on them.

## Monitoring and logging

- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000
- Prometheus scrapes `api:5000/metrics`.
- Grafana has provisioned Prometheus and Loki data sources.
- Promtail tails Docker container JSON log files and sends them to Loki.
- Explore logs in Grafana using `{container="api"}` or `{container="frontend"}`.

The API exports request counters and latency histograms. This starter does not include host-level or Docker daemon metrics; add Node Exporter/cAdvisor if infrastructure-level metrics are required.

## Tests

Run API tests in the running development stack:

```bash
docker compose -f compose.yaml -f compose.dev.yaml exec api pytest
```

Or locally with a Python virtual environment:

```bash
cd backend
python -m venv .venv
# Activate the environment, then:
pip install -r requirements.txt
pytest
```

## Security and operational checklist

- [ ] Replace all example passwords and secrets.
- [ ] Keep environment files out of Git.
- [ ] Use TLS for external traffic.
- [ ] Keep the database on a private network.
- [ ] Restrict monitoring interfaces to trusted operators.
- [ ] Configure automated database backups and restore tests.
- [ ] Pin and scan container images.
- [ ] Set resource limits appropriate to the deployment platform.
- [ ] Configure log retention and disk capacity for Loki.
- [ ] Add authentication/authorization before exposing task data to users.
- [ ] Review CORS, rate limits, and request-size limits for your use case.

## Repository layout

```text
.
├── backend/
│   ├── Dockerfile
│   ├── app.py
│   ├── requirements.txt
│   └── tests/
├── frontend/
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   ├── index.html
│   └── src/
├── database/
│   ├── Dockerfile
│   └── init/
├── monitoring/
│   ├── prometheus/
│   ├── grafana/provisioning/
│   └── loki/
├── compose.yaml
├── compose.dev.yaml
├── compose.staging.yaml
├── compose.production.yaml
├── .env.example
└── .gitignore
```
