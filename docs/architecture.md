# Architecture

## Architectural Style

FastAPI Proxy Server is organized as a modular monolith with independently running background workers.

The Domain and Application layers remain independent of FastAPI, Redis, Celery, and database drivers.

## Request Lifecycle

```mermaid
flowchart TD
    A[HTTP Request] --> B[Rate Limit Middleware]
    B --> C{Quota Allowed?}
    C -->|No| D[Publish Rate Limit Event]
    D --> E[HTTP 429]
    C -->|Yes| F[Proxy Endpoint]
    F --> G[Forward Proxy Use Case]
    G --> H{Cache Hit?}
    H -->|Yes| I[Cached Result]
    H -->|No| J[HTTPX Upstream Request]
    J --> K[Cache Persistence]
    K --> L[Response]
    I --> L
```

Event publication failures can affect the rejection flow. A dedicated delivery and failure policy remains part of the future security architecture.

## Infrastructure Responsibilities

Redis stores cached responses, rate-limit counters, Celery messages, and task results.

Celery executes background tasks outside the HTTP request-processing context.

MongoDB stores operational events and application logs.

PostgreSQL provides relational database infrastructure for future persistence requirements.

## Resource Lifecycle

HTTP and Redis resources are released through the application shutdown mechanism. MongoDB operations use scoped clients.

Application-scoped dependency ownership and concurrent lifecycle isolation will be consolidated in subsequent architecture refactoring milestones.

## Known Limitations

- Comprehensive SSRF protection is not implemented.
- PostgreSQL security audit models and migrations are planned.
- Distributed delivery guarantees are not yet formalized.
- Monitoring and distributed tracing remain future extensions.