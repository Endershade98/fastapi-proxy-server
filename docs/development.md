# Development Guide

## Development Workflow

The project follows a branch-based development workflow:

- `main`: approved release baselines.
- `dev`: integrated development.
- `feat/*`: feature development.
- `fix/*`: defect corrections.
- `FPS-*`: architectural and functional epics.

Development branches originate from `dev`.

## Python Environment

Python 3.12 is the reference runtime.

Linux and macOS:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Static Analysis

```bash
python -m pip check
python -m pyright app/
```

## Unit Tests

Unit tests are located in `tests/unit/`.

```bash
python -m pytest tests/unit/ -ra
```

## Independent QA Environment

Infrastructure integration tests must not use the Redis instance belonging to the application deployment.

A standalone Redis QA environment is provided in:

`docker/docker-compose.qa.yml`

This file is an independent Compose configuration, not an override of the application deployment.

Start the QA environment:

```bash
docker compose -f docker/docker-compose.qa.yml up -d --wait
```

The default Redis QA port is 26379.

If the port is occupied, configure `QA_REDIS_PORT` and use the same port in the test environment variables.

## Regression Suite

Linux and macOS:

```bash
REDIS_HOST=127.0.0.1 \
REDIS_PORT=26379 \
REDIS_URL=redis://127.0.0.1:26379/0 \
CELERY_BROKER_URL=redis://127.0.0.1:26379/1 \
CELERY_RESULT_BACKEND=redis://127.0.0.1:26379/2 \
python -m pytest -ra
```

Windows PowerShell:

```powershell
$env:REDIS_HOST = "127.0.0.1"
$env:REDIS_PORT = "26379"
$env:REDIS_URL = "redis://127.0.0.1:26379/0"
$env:CELERY_BROKER_URL = "redis://127.0.0.1:26379/1"
$env:CELERY_RESULT_BACKEND = "redis://127.0.0.1:26379/2"

python -m pytest -ra
```

Use a dedicated shell session for QA environment variables and close it after testing.

The standalone Redis environment supports the current Redis integration suite. It does not replace full system validation involving MongoDB, PostgreSQL, and a running Celery worker.

## QA Environment Shutdown

```bash
docker compose -f docker/docker-compose.qa.yml down
```

## Continuous Integration

GitHub Actions performs:

- Dependency consistency checks.
- Static type analysis.
- Unit regression testing.
- Redis integration testing.
- Docker Compose configuration validation.
- Application image build validation.

CI does not replace independent system-level release validation.

## System Validation

Release candidates require verification of:

- Fresh installation and service startup.
- Proxy forwarding and cache behavior.
- Rate-limit enforcement.
- Celery task execution.
- MongoDB authentication and event persistence.
- PostgreSQL authentication and connectivity.
- Container resource ownership.
- Persistence across restarts.
- Graceful shutdown.

See [Docker Deployment](deployment.md) for isolated deployment instructions.

## Architecture Requirements

Domain and Application must remain independent of infrastructure frameworks.

External dependencies are connected through application ports, infrastructure adapters, and bootstrap configuration.

## Merge Requirements

Changes require successful applicable CI checks, independent QA approval, and maintainer approval before merging.

Do not commit local credentials, generated test reports, database dumps, or private audit logs.