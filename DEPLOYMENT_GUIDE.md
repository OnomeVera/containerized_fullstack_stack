# Deployment Guide

## 1. Prepare the host

Install Docker Engine and the Compose plugin (Linux), or Docker Desktop (Windows/macOS). Ensure the Docker daemon is running.

## 2. Configure secrets

Create `.env` from `.env.example`. Use unique random values for all secrets. `DATABASE_URL` must contain the same database username, password, database name, and the internal Compose hostname `db`.

Avoid special characters in the sample connection-string password unless URL-encoded. For production, prefer a secret manager and inject credentials at runtime.

## 3. Development deployment

```bash
docker compose -f compose.yaml -f compose.dev.yaml up --build -d
docker compose -f compose.yaml -f compose.dev.yaml ps
docker compose -f compose.yaml -f compose.dev.yaml logs -f
```

The API is exposed on port 5000 and Vite on 5173. The database is not published to the host.

## 4. Staging deployment

Create `.env.staging` and set staging-only credentials. Then:

```bash
docker compose --env-file .env.staging -f compose.yaml -f compose.staging.yaml -p fullstack-staging up --build -d
docker compose --env-file .env.staging -f compose.yaml -f compose.staging.yaml -p fullstack-staging ps
```

Open the staging frontend at port 8081. Grafana is bound to localhost port 3001.

## 5. Production deployment

Create `.env.production` outside source control. Use a secure secret manager in a real deployment. Start:

```bash
docker compose --env-file .env.production -f compose.yaml -f compose.production.yaml -p fullstack-prod up --build -d
```

The frontend binds to localhost:8080 for a host reverse proxy. Monitoring endpoints are not publicly published in this variant. Configure TLS, firewall rules, backup scheduling, alerting, image scanning, and a deployment rollback process at the host/platform layer.

## 6. Verify

```bash
docker compose ps
curl http://localhost:8080/health
curl http://localhost:8080/ready
curl http://localhost:8080/api/tasks
```

For development, use ports 5173 and 5000. For staging, use frontend port 8081.

A healthy container does not guarantee the whole system is ready for user traffic. Verify API readiness, frontend access, database connectivity, and a create/list/update/delete API workflow.

## 7. Rollback

Keep the previous known-good image tags. Redeploy the previous image versions and verify health/readiness. Compose alone does not provide automated rolling rollback; use an orchestrator or deployment controller for zero-downtime rollout and automated rollback.

## 8. Important production hardening

This is a functional starter, not a complete hardened public SaaS. Before internet exposure:
- Implement user authentication, authorization, and per-user data ownership.
- Replace permissive CORS with explicit trusted origins.
- Add API rate limiting and request-size limits.
- Use TLS and secure headers.
- Store secrets in a secret manager.
- Pin images by immutable digest and scan them.
- Define CPU/memory limits and disk-retention policies.
- Back up PostgreSQL off-host and test restore.
- Protect Grafana and restrict Loki/Prometheus access.
- Review Docker socket access; Promtail's Docker log collection mounts the Docker socket read-only, but read-only mounting does not make the API harmless. Consider a socket proxy or an alternative log shipping agent.
