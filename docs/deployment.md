# Docker Deployment

## Requirements

- Git
- Docker Engine or Docker Desktop
- Docker Compose v2

The host does not require a separate Python environment or locally installed database servers.

## Fresh Installation

Clone the repository:

```bash
git clone https://github.com/Endershade98/fastapi-proxy-server.git
cd fastapi-proxy-server
```

Create `.env` from `.env.example` and replace all placeholder credentials.

Validate the configuration:

```bash
docker compose config --quiet
```

Build and start the application:

```bash
docker compose up --build -d --wait
```

Inspect the deployment:

```bash
docker compose ps
```

The API documentation is available at:

http://localhost:8000/docs

Use the configured `APP_PORT` if the default port has been changed.

## Services

The deployment includes:

- FastAPI web application
- Celery worker
- Redis
- PostgreSQL
- MongoDB

The web application and worker use the same application image.

Only the HTTP API is published to the host.

## Health Checks

| Service | Health check |
|---|---|
| Web | TCP connectivity |
| Celery | Worker inspection ping |
| Redis | Redis ping |
| PostgreSQL | pg_isready |
| MongoDB | Authenticated database ping |

Health checks provide basic service availability information.

The web health check does not validate the full request pipeline. PostgreSQL availability does not establish successful application authentication or query execution.

## Logs

```bash
docker compose logs --tail=100
```

Follow application and worker logs:

```bash
docker compose logs -f web celery
```

## Shutdown

Stop and remove application containers:

```bash
docker compose down
```

Named volumes are preserved.

## Persistence

Redis, PostgreSQL, and MongoDB use dedicated named volumes.

Do not remove volumes containing required data.

Database initialization scripts do not run again when an existing initialized volume is reused.

## Upgrading an Existing Deployment

Previous project versions may use different container names, volume names, and published ports.

Inspect existing Compose projects before upgrading:

```bash
docker compose ls
docker volume ls
```

Preserve existing data and configuration before starting a replacement deployment.

Do not use global Docker cleanup commands as part of the upgrade procedure.

Existing database data may require an explicit migration.

## Isolated Deployment Validation

When an older deployment is still present, validate the new version using a separate Compose project and a dedicated environment file.

Create a local `.env.portability-qa` file from `.env.example`.

Configure unique credentials and an available API port.

For example, set `APP_PORT=28080`.

Start the isolated deployment:

```bash
docker compose \
  -p fastapi-proxy-server-portability-qa \
  --env-file .env.portability-qa \
  up --build -d --wait
```

Inspect its services:

```bash
docker compose \
  -p fastapi-proxy-server-portability-qa \
  --env-file .env.portability-qa \
  ps
```

Stop the isolated deployment without deleting its volumes:

```bash
docker compose \
  -p fastapi-proxy-server-portability-qa \
  --env-file .env.portability-qa \
  down
```

A separate project name isolates containers, networks, and named volumes. The application image tag is shared with the default deployment.

## Troubleshooting

### API port already in use

Change `APP_PORT` in the environment file.

### Missing configuration

Define all required variables described in [Configuration](configuration.md).

### MongoDB authentication failure

Check whether the existing database volume was initialized with different credentials.

### Container startup failure

Inspect the affected service logs before modifying configuration or deleting data.

## Security

This deployment is intended for trusted local environments.

Public-facing deployment is not supported. Do not remove the loopback binding without implementing and validating the necessary security controls.