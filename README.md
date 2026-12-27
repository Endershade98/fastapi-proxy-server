# FastAPI Proxy Server

**An asynchronous HTTP proxy and extensible API gateway built with FastAPI, Clean Architecture, and Docker.**

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)
![License](https://img.shields.io/badge/License-MIT-green)

## Overview

FastAPI Proxy Server is a backend engineering project designed to explore the architecture of an asynchronous application-level proxy.

The system combines HTTP request forwarding, distributed caching, IP-based rate limiting, background task processing, and event persistence within a modular architecture.

Its primary engineering goals are maintainability, infrastructure isolation, asynchronous resource management, reproducible deployment, and extensibility.

> **Project status:** Portable development release. Intended for local development, educational use, and technical evaluation. Public-facing deployment is not supported at this stage.

## Features

| Capability | Implementation |
|---|---|
| HTTP forwarding | FastAPI and HTTPX |
| Response caching | Redis with configurable TTL |
| Rate limiting | IP-based fixed-window policy |
| Atomic counters | Redis atomic operations |
| Background processing | Celery workers |
| Task status | Framework-independent application models |
| Event persistence | MongoDB |
| Relational database infrastructure | PostgreSQL and SQLAlchemy |
| Containerized deployment | Docker Compose |
| Configuration | Environment variables and Pydantic Settings |

PostgreSQL is provisioned for future relational persistence and security audit capabilities. A complete relational audit subsystem is not yet implemented.

## Architecture

The project follows Clean Architecture and Domain-Driven Design principles.

```mermaid
flowchart TD
    I[Interfaces] --> A[Application]
    A --> D[Domain]
    INF[Infrastructure] --> A
    INF --> D
    B[Bootstrap] --> I
    B --> A
    B --> INF
```

The dependency rule keeps business logic independent of external frameworks and infrastructure technologies.

### Architectural layers

- **Domain:** business rules, policies, value objects, and domain events.
- **Application:** use cases, DTOs, and infrastructure-independent ports.
- **Interfaces:** FastAPI endpoints, HTTP schemas, and middleware.
- **Infrastructure:** Redis, HTTPX, Celery, MongoDB, and PostgreSQL adapters.
- **Bootstrap:** dependency construction and resource lifecycle management.
- **Configuration:** environment-driven application settings.

### Deployment architecture

```mermaid
flowchart TD
    C[API Client] --> W[FastAPI Gateway]
    W --> U[Upstream HTTP Service]
    W --> R[Redis]
    R --> T[Celery Worker]
    T --> M[MongoDB]
    P[PostgreSQL]
```

PostgreSQL is available within the deployment environment for relational persistence extensions.

## Technology Stack

| Technology | Responsibility |
|---|---|
| Python 3.12 | Container runtime |
| FastAPI | REST API |
| Uvicorn | ASGI server |
| HTTPX | Asynchronous HTTP client |
| Redis | Cache, rate limiting, broker, task results |
| Celery | Background task execution |
| MongoDB | Event and log persistence |
| PostgreSQL | Relational database infrastructure |
| SQLAlchemy / asyncpg | Asynchronous PostgreSQL access |
| Pydantic | Configuration and data validation |
| Pytest / Pyright | Testing and static analysis |
| Docker Compose | Local infrastructure orchestration |

## Quick Start

### Prerequisites

- Git
- Docker Engine or Docker Desktop
- Docker Compose v2

Python and database servers do not need to be installed directly on the host.

### 1. Clone the repository

```bash
git clone https://github.com/Endershade98/fastapi-proxy-server.git
cd fastapi-proxy-server
```

### 2. Configure the environment

Linux and macOS:

```bash
cp .env.example .env
```

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Open `.env` and replace all placeholder passwords and secrets with unique values.

Never commit the resulting `.env` file.

### 3. Start the application

```bash
docker compose up --build -d --wait
```

Inspect the service status:

```bash
docker compose ps
```

Follow the application logs:

```bash
docker compose logs -f web celery
```

### 4. Open the API

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- OpenAPI specification: http://localhost:8000/openapi.json

The default port can be changed through `APP_PORT` in `.env`.

## API Usage

### Forward an HTTP request

**POST /proxy/**

```bash
curl -X POST http://localhost:8000/proxy/ \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://httpbin.org/get",
    "ttl": 60
  }'
```

This example requires internet connectivity and availability of the external demonstration service.

Repeat the request before the configured cache entry expires to observe the cache-hit behavior.

### Retrieve task status

**GET /tasks/{task_id}**

```bash
curl http://localhost:8000/tasks/YOUR_TASK_ID
```

Task identifiers are obtained from task submission mechanisms. The status endpoint does not submit a new task.

An unknown task identifier may be reported as pending by the Celery result backend.

### Rate limiting

The default configuration allows 100 requests per IP address within a 60-second fixed window.

Responses expose rate-limit information through HTTP headers:

- `X-RateLimit-Limit`
- `X-RateLimit-Remaining`
- `X-RateLimit-Window`

Requests exceeding the configured quota receive HTTP 429 with a `Retry-After` header when the rate-limit rejection flow completes successfully.

## Configuration

| Variable | Default or example | Description |
|---|---|---|
| APP_PORT | 8000 | Host API port |
| RATE_LIMIT_REQUESTS | 100 | Requests per window |
| RATE_LIMIT_WINDOW | 60 | Window duration in seconds |
| CELERY_CONCURRENCY | 2 | Worker process count |
| POSTGRES_DATABASE_NAME | fastapi_proxy_postgres_db | PostgreSQL database |
| MONGO_DATABASE_NAME | fastapi_proxy_mongo_db | MongoDB database |
| KEY_SECRET | User-defined | Reserved application secret |

Database credentials are configured through `.env`.

The Compose deployment configures service discovery using Docker service names rather than host-specific IP addresses.

## Docker Services

| Service | Responsibility |
|---|---|
| web | FastAPI application |
| celery | Background worker |
| redis | Cache, rate limiting, broker and result backend |
| postgres | Relational database infrastructure |
| mongo | Document database and event storage |

Only the HTTP API is published to the host, using a loopback address.

The database services communicate through the Compose network.

## Managing the Environment

Stop services while preserving containers and data:

```bash
docker compose stop
```

Restart services:

```bash
docker compose start
```

Rebuild after source changes:

```bash
docker compose up --build -d
```

Remove containers and the Compose network while preserving named volumes:

```bash
docker compose down
```

To inspect individual services:

```bash
docker compose logs web
docker compose logs celery
docker compose logs redis
docker compose logs postgres
docker compose logs mongo
```

### Resetting local data

**Warning:** The following command permanently removes the named volumes associated with this Compose project.

```bash
docker compose down -v
```

Use it only when the stored data is no longer needed.

## Project Structure

```text
fastapi-proxy-server/
├── app/
│   ├── application/
│   ├── bootstrap/
│   ├── config/
│   ├── domain/
│   ├── infrastructure/
│   ├── interfaces/
│   └── main.py
├── docker/
│   ├── Dockerfile
│   └── mongo-init.js
├── docs/
├── tests/
├── .github/
│   └── workflows/
├── .env.example
├── .dockerignore
├── compose.yaml
├── requirements.txt
├── CHANGELOG.md
├── CONTRIBUTING.md
├── SECURITY.md
├── LICENSE
└── README.md
```

## Development and Quality Assurance

The project uses unit tests, infrastructure integration tests, static type analysis, and independent code review.

The release process requires validation of application startup, resource cleanup, distributed task execution, database connectivity, and regression behavior.

See [Development Guide](docs/development.md) for additional information.

## Security Notice

This project is intended for trusted local development environments.

The proxy accepts user-supplied upstream URLs. Comprehensive SSRF protection, destination filtering, authentication, and security policies are planned for future releases.

Do not expose the service to untrusted networks or use it as a public proxy.

Docker isolation and loopback port binding do not replace application-level security controls.

See [Security Policy](SECURITY.md).

## Documentation

- [Architecture](docs/architecture.md)
- [Configuration](docs/configuration.md)
- [Docker Deployment](docs/deployment.md)
- [Development Guide](docs/development.md)
- [Project Roadmap](docs/roadmap.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)

## Roadmap

| Milestone | Objective |
|---|---|
| v0.1.0 | Portable development release |
| v0.2.0 | Infrastructure refactoring |
| v0.3.0 | Bootstrap and interfaces consolidation |
| v0.4.0 | Security and persistence |
| v0.5.0 | Async processing and event streaming |
| v0.6.0 | Monitoring and observability |
| v1.0.0 | First stable release |

Future extensions include Kafka, Prometheus, Grafana, advanced security policies, and resilience improvements.

Kubernetes and Helm are planned for a later development stage.

## License

This project is distributed under the [MIT License](LICENSE).

## Author

Developed and maintained by [Endershade98](https://github.com/Endershade98).