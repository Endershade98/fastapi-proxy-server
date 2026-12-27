# Configuration

FastAPI Proxy Server uses environment-based configuration managed through Pydantic Settings and Docker Compose.

## Initial Configuration

Copy `.env.example` to `.env` before starting the application.

Linux and macOS:

```bash
cp .env.example .env
```

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Replace all placeholder passwords and secrets with unique values.

Never commit the resulting `.env` file.

## Required Variables

The following variables must be defined and non-empty:

| Variable | Description |
|---|---|
| `KEY_SECRET` | Reserved application secret |
| `POSTGRES_DATABASE_NAME` | PostgreSQL database name |
| `POSTGRES_DATABASE_USER` | PostgreSQL username |
| `POSTGRES_DATABASE_PASSWORD` | PostgreSQL password |
| `MONGO_DATABASE_NAME` | MongoDB application database |
| `MONGO_DATABASE_USER` | MongoDB application username |
| `MONGO_DATABASE_PASSWORD` | MongoDB application password |
| `MONGO_ROOT_USER` | MongoDB administrator username |
| `MONGO_ROOT_PASSWORD` | MongoDB administrator password |

Docker Compose rejects missing or empty required variables before creating application containers.

This validation does not enforce password strength or reject placeholder values.

## Optional Variables

| Variable | Default | Description |
|---|---|---|
| `APP_PORT` | 8000 | Host-facing API port |
| `RATE_LIMIT_REQUESTS` | 100 | Maximum requests per rate-limit window |
| `RATE_LIMIT_WINDOW` | 60 | Rate-limit window in seconds |
| `CELERY_CONCURRENCY` | 2 | Worker process count |
| `QA_REDIS_PORT` | 26379 | Host port for the independent Redis QA environment |

## Redis

The application deployment uses three logical Redis databases:

| Database | Responsibility |
|---|---|
| 0 | Application cache and rate limiting |
| 1 | Celery broker |
| 2 | Celery result backend |

These databases share one Redis instance. Logical database separation is not a security or resource-isolation boundary.

## PostgreSQL

PostgreSQL credentials are supplied through the `POSTGRES_DATABASE_*` variables.

The application uses SQLAlchemy with the asyncpg driver.

The database is provisioned for relational persistence extensions. A complete relational security audit subsystem is not yet implemented.

## MongoDB

The administrator account initializes the database.

A separate application account receives `readWrite` permissions on the configured application database.

Initialization scripts execute when a new database volume is initialized.

Changing credentials in `.env` does not automatically update accounts stored in existing database volumes.

## Configuration Validation

Validate the local configuration without printing resolved credentials:

```bash
docker compose config --quiet
```

The example configuration can also be checked without starting containers:

```bash
docker compose --env-file .env.example config --quiet
```

A successful configuration check does not demonstrate database connectivity or application readiness.

## Networking

The API is published on the host loopback interface.

Redis, MongoDB, and PostgreSQL are not published to host ports in the default application deployment.

The application deployment is intended for trusted local development environments.

## Secret Management

- Use distinct database passwords.
- Replace all example credentials.
- Keep local environment files outside version control.
- Do not publish resolved Compose configurations containing credentials.
- Do not expose the application to untrusted networks.