
# FastAPI Proxy Server

An asynchronous HTTP fetching proxy built with FastAPI, featuring Redis-backed response caching, IP-based rate limiting, retry policies, and upstream error handling.

The project explores backend infrastructure patterns for managing outbound HTTP communication, reducing redundant upstream requests, and handling transient failures through asynchronous I/O.

**Status:** Functional prototype under active development. Production hardening and performance validation remain ongoing engineering objectives.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [System Architecture](#system-architecture)
- [Request Lifecycle](#request-lifecycle)
- [Engineering Design](#engineering-design)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Quickstart](#quickstart)
- [Configuration](#configuration)
- [API Reference](#api-reference)
- [Testing](#testing)
- [Security Considerations](#security-considerations)
- [Performance Evaluation](#performance-evaluation)
- [Known Limitations](#known-limitations)
- [Engineering Roadmap](#engineering-roadmap)

## Overview

Backend systems frequently communicate with external HTTP services that introduce network latency, transient failures, inconsistent response formats, and dependency availability concerns.

FastAPI Proxy Server provides an application-level interface for fetching remote HTTP resources while exploring several infrastructure concerns:

- Avoiding redundant upstream requests through response caching.
- Controlling incoming request frequency.
- Handling upstream timeouts and transient failures.
- Separating HTTP transport, caching, and application logic.
- Supporting asynchronous network I/O.
- Establishing testable boundaries between application components.

The current implementation exposes a POST endpoint that accepts a target URL and performs an outbound HTTP GET request.

It is not a transparent reverse proxy or a general-purpose API gateway.

## Features

| Feature | Implementation |
| --- | --- |
| Asynchronous API | FastAPI |
| Outbound HTTP requests | HTTPX AsyncClient |
| Response caching | Redis with TTL-based expiration |
| Rate limiting | Redis-backed per-IP counters |
| Retry policy | Exponential backoff |
| Timeout handling | Configurable HTTPX timeout |
| Upstream error handling | Application-specific exceptions |
| Request validation | Pydantic URL validation |
| Response processing | JSON parsing with text fallback |
| Containerization | Docker and Docker Compose |
| Testing | Unit, integration-oriented, and API-level tests |

## System Architecture

The application follows a layered design that separates API handling, application orchestration, HTTP transport, and caching infrastructure.

```mermaid
flowchart TD
    Client["API Client"]

    subgraph Application["FastAPI Application"]
        Middleware["Rate Limiter Middleware"]
        API["Proxy Endpoint"]
        Schema["Pydantic Request Validation"]
        Service["ProxyService"]
        Cache["CacheService"]
        HTTP["HTTPX Client"]

        Middleware --> API
        API --> Schema
        Schema --> Service
        Service --> Cache
        Service -->|Cache miss| HTTP
    end

    Redis[("Redis")]
    Upstream["External HTTP Service"]

    Client -->|POST /proxy/| Middleware
    Middleware -->|Rate counters| Redis
    Cache <-->|Read and write| Redis
    HTTP -->|HTTP GET| Upstream
    Upstream -->|Response| HTTP
```

### Component Responsibilities

| Component | Responsibility |
| --- | --- |
| API Layer | Request validation and HTTP response mapping |
| ProxyService | Coordinates caching, upstream requests, and response processing |
| CacheService | Serializes and retrieves cached responses |
| HTTP Client | Executes outbound requests and applies retry policies |
| Rate Limiter | Tracks incoming requests by client IP |
| Redis | Stores response cache entries and rate limiting counters |
| Configuration | Provides environment-based application settings |

The separation of responsibilities reduces direct coupling between endpoint handling and infrastructure operations.

The current architecture uses concrete service dependencies rather than a fully abstracted ports-and-adapters model.

## Request Lifecycle

```mermaid
sequenceDiagram
    participant C as Client
    participant M as Rate Limiter
    participant A as FastAPI Endpoint
    participant P as ProxyService
    participant R as Redis
    participant H as HTTP Client
    participant U as Upstream

    C->>M: POST /proxy/
    M->>R: INCR rate:client_ip
    R-->>M: Request counter

    opt First request in window
        M->>R: EXPIRE key 60 seconds
    end

    alt Rate limit exceeded
        M-->>C: HTTP 429
    else Request allowed
        M->>A: Forward request
        A->>P: forward_request(url)
        P->>R: GET proxy:url

        alt Cache hit
            R-->>P: Cached response
        else Cache miss
            R-->>P: No cached value
            P->>H: fetch(url)
            H->>U: HTTP GET
            U-->>H: Response or failure

            opt Recoverable failure
                Note over H,U: Retry within configured attempt limit
            end

            H-->>P: Response or exception

            opt Response processed successfully
                P->>R: SET response with TTL
            end
        end

        P-->>A: Result or error
        A-->>C: HTTP response
    end
```

The diagram represents the normal request flow and upstream failure handling. Unexpected Redis failures are not fully represented.

## Engineering Design

### Asynchronous HTTP Communication

The service uses FastAPI asynchronous endpoints and HTTPX AsyncClient to perform outbound network operations.

Asynchronous I/O allows the application to suspend execution while waiting for external services rather than blocking the event loop.

This model is appropriate for network-bound workloads.

The current implementation creates an AsyncClient for each request attempt. A lifespan-managed shared client is planned to enable persistent connection pooling and more efficient resource management.

### Redis Response Caching

The application follows a cache-aside approach.

1. Generate a cache key from the target URL.
2. Attempt to retrieve a cached response.
3. Return the cached result when available.
4. Fetch the upstream resource on a cache miss.
5. Process and store the response in Redis.

Current cache configuration:

| Property | Value |
| --- | --- |
| Strategy | Cache-aside |
| Cache key | `proxy:{url}` |
| Serialization | JSON |
| Default TTL | 60 seconds |
| Expiration | Redis-managed |

```mermaid
flowchart TD
    Request["Proxy Request"] --> Lookup["Redis Cache Lookup"]
    Lookup --> Decision{"Cache hit?"}
    Decision -->|Yes| Cached["Return Cached Result"]
    Decision -->|No| Fetch["Fetch Upstream Resource"]
    Fetch --> Process["Process Response"]
    Process --> Store["Store Result with TTL"]
    Store --> Return["Return Result"]
```

#### Trade-offs

Using Redis enables cache sharing across application instances and avoids storing cached responses exclusively in application memory.

However, it introduces an external infrastructure dependency and additional network operations.

TTL-based expiration provides a simple freshness policy, but it does not guarantee that cached data reflects the latest upstream state.

The current cache key does not include response-processing options. HTTP cache-control semantics and cache stampede protection are also outside the current implementation.

### Rate Limiting

Incoming requests are limited using Redis counters associated with the client IP address.

| Property | Value |
| --- | --- |
| Identifier | Client IP address |
| Redis key | `rate:{client_ip}` |
| Request limit | 10 requests |
| Window | 60 seconds |
| Rejection status | HTTP 429 |

The first request initializes the counter and its expiration period. Subsequent requests increment the same counter until the key expires.

This implements a simple fixed-duration counter window anchored to the first request.

#### Trade-offs

Redis-backed counters provide a foundation for sharing rate limiting state across application instances.

The fixed-window approach is straightforward, but it allows bursts near window boundaries and is less precise than sliding-window or token-bucket algorithms.

The current implementation performs increment and expiration as separate Redis operations. An interruption between these operations may leave a counter without an expiration.

An atomic Redis operation is planned to address this limitation.

### Retry and Failure Handling

The HTTP client retries requests following:

- HTTPX timeout exceptions.
- HTTPX request errors.
- Upstream HTTP 5xx responses.

The delay between attempts follows an exponential backoff strategy:

```text
delay = BACKOFF_FACTOR * 2^(attempt - 1)
```

The `MAX_RETRIES` setting currently represents the total number of attempts, rather than the number of retries following the initial request.

```mermaid
flowchart TD
    Start["Outbound HTTP Request"] --> Attempt["Execute Attempt"]
    Attempt --> Result{"Retryable failure?"}

    Result -->|No| Response["Return Upstream Response"]
    Result -->|Yes| Backoff["Wait with Exponential Backoff"]

    Backoff --> Remaining{"Attempts remaining?"}
    Remaining -->|Yes| Attempt
    Remaining -->|No| Error["Raise Mapped Upstream Error"]
```

#### Trade-offs

Retrying transient failures can improve request completion rates, but it also increases latency and may increase load on an unhealthy upstream service.

The current retry policy is applied to outbound GET requests.

The implementation does not yet include:

- Randomized jitter.
- A cumulative end-to-end request deadline.
- Circuit breaking.
- Retry budgets.
- Upstream concurrency limits.
- Early termination of backoff after the final failed attempt.

These mechanisms are planned as part of future resilience improvements.

### Response Processing

The proxy attempts to parse upstream responses as JSON and falls back to plain text when JSON parsing fails.

The public API returns an application-level response envelope containing the upstream status code and processed response data.

Upstream status codes are not transparently forwarded in every case.

For normal processed responses, the endpoint can return HTTP 200 while exposing the original upstream status code inside the response body.

### Architectural Trade-offs

| Decision | Benefit | Limitation |
| --- | --- | --- |
| Asynchronous I/O | Suitable for concurrent network-bound operations | Requires careful timeout and resource management |
| Redis cache | Shared state and TTL expiration | Introduces dependency availability concerns |
| IP-based rate limiting | Simple request control | Shared IPs may affect unrelated users |
| Fixed-window counters | Low implementation complexity | Boundary bursts and limited fairness |
| Exponential backoff | Reduces immediate repeated attempts | Adds latency and requires retry coordination |
| Layered architecture | Separates component responsibilities | Concrete dependencies remain in application code |
| URL-based cache keys | Simple lookup strategy | Limited cache identity and potentially long keys |
| Response buffering | Straightforward response processing | Increased memory usage for large responses |
| Docker Compose | Reproducible service topology | Current configuration is development-oriented |

## Technology Stack

| Domain | Technology |
| --- | --- |
| Language | Python 3.12 Docker runtime |
| API Framework | FastAPI |
| ASGI Server | Uvicorn |
| HTTP Client | HTTPX |
| Data Validation | Pydantic |
| Configuration | Pydantic Settings |
| Caching and Rate Limiting | Redis |
| Containerization | Docker, Docker Compose |
| Testing | Pytest, pytest-asyncio, pytest-mock |

## Project Structure

```text
fastapi-proxy-server/
├── app/
│   ├── api/
│   │   ├── router.py
│   │   └── routes/
│   │       └── proxy.py
│   ├── cache/
│   │   ├── cache_service.py
│   │   └── redis_client.py
│   ├── clients/
│   │   └── http_client.py
│   ├── core/
│   │   ├── config.py
│   │   ├── dependencies.py
│   │   ├── exceptions.py
│   │   └── logging.py
│   ├── middleware/
│   │   └── rate_limiter.py
│   ├── schemas/
│   │   └── proxy.py
│   ├── services/
│   │   └── proxy_service.py
│   ├── utils/
│   │   └── hashing.py
│   └── main.py
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── e2e/
│   └── conftest.py
├── pytest.ini
├── requirements.txt
├── LICENSE
└── README.md
```

The `dependencies.py` and `hashing.py` modules are currently reserved for future implementation.

## Quickstart

### Prerequisites

- Git
- Docker Engine
- Docker Compose v2

Python 3.12 is recommended for local development outside Docker.

> Security notice: Run this prototype only in a trusted, isolated development environment. The current API accepts user-supplied URLs and does not implement a complete SSRF protection policy.

### 1. Clone the Repository

```bash
git clone https://github.com/Endershade98/fastapi-proxy-server.git
cd fastapi-proxy-server
```

### 2. Configure Environment Variables

Create a `.env` file in the repository root:

```dotenv
APP_NAME=FastAPI Proxy Server
REDIS_URL=redis://redis:6379/0
TIMEOUT=5
MAX_RETRIES=3
BACKOFF_FACTOR=0.5
```

These are suggested development configuration values, not application-defined defaults.

The Compose configuration loads this file into the application container.

### 3. Resolve the Missing Runtime Dependency

The current `requirements.txt` does not explicitly declare `pydantic-settings`, although it is imported by the application.

Before building the image, add the following dependency to `requirements.txt` if it is still missing:

```text
pydantic-settings
```

This is a temporary setup requirement until the dependency manifest is corrected.

### 4. Start the Application

From the repository root:

```bash
docker compose -f docker/docker-compose.yml up --build -d
```

Inspect the service state:

```bash
docker compose -f docker/docker-compose.yml ps
```

Inspect application logs:

```bash
docker compose -f docker/docker-compose.yml logs -f app
```

Once the application has started, the following interfaces should be available:

| Interface | Address |
| --- | --- |
| API | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| OpenAPI Specification | http://localhost:8000/openapi.json |

The Compose configuration starts Redis as a separate service.

The application connects to Redis using the internal Compose service hostname `redis`.

Redis is also published to the host on port `6390` by the current development configuration.

### 5. Verify the Application

```bash
curl -X POST http://localhost:8000/proxy/ \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://jsonplaceholder.typicode.com/todos/1"
  }'
```

This smoke test requires external network connectivity and availability of the example upstream API.

### 6. Stop the Environment

```bash
docker compose -f docker/docker-compose.yml down
```

The current Compose configuration is intended for local development. It uses source-code bind mounts and Uvicorn automatic reloading.

It should not be exposed directly to untrusted networks.

## Configuration

Application settings are loaded from environment variables and the root `.env` file.

| Variable | Type | Example | Description |
| --- | --- | --- | --- |
| `APP_NAME` | String | FastAPI Proxy Server | Application name setting |
| `REDIS_URL` | String | redis://redis:6379/0 | Redis connection URL |
| `TIMEOUT` | Integer | 5 | HTTPX timeout setting in seconds |
| `MAX_RETRIES` | Integer | 3 | Maximum total outbound attempts |
| `BACKOFF_FACTOR` | Float | 0.5 | Exponential backoff multiplier |

All five settings should be provided explicitly to avoid configuration validation failures.

`APP_NAME` is currently a configuration field; the FastAPI application title remains hard-coded.

The following values are currently defined in application code:

| Setting | Current Value |
| --- | --- |
| Cache TTL | 60 seconds |
| Rate limit | 10 requests |
| Rate limiting window | 60 seconds |
| API container port | 8000 |
| Redis container port | 6379 |
| Published Redis host port | 6390 |

Externalizing operational limits is planned as a future improvement.

## API Reference

### Fetch an HTTP Resource

```http
POST /proxy/
Content-Type: application/json
```

#### Request Body

```json
{
  "url": "https://jsonplaceholder.typicode.com/todos/1"
}
```

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `url` | HTTP URL | Yes | Target resource to fetch |

The URL is validated using Pydantic's `HttpUrl` type.

No additional public request options are currently supported.

### Example Response

Outer HTTP status: `200 OK`

```json
{
  "status_code": 200,
  "data": {
    "userId": 1,
    "id": 1,
    "title": "delectus aut autem",
    "completed": false
  }
}
```

This is an illustrative response based on the example upstream API.

The `data` field may contain a JSON value or a plain-text string.

The `status_code` field represents the upstream response status.

### Python Client Example

```python
import asyncio

import httpx


async def main():
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.post(
            "http://localhost:8000/proxy/",
            json={
                "url": "https://jsonplaceholder.typicode.com/todos/1"
            },
        )

        response.raise_for_status()
        print(response.json())


if __name__ == "__main__":
    asyncio.run(main())
```

### Error Responses

| HTTP Status | Condition |
| --- | --- |
| 422 | Invalid or missing request URL |
| 429 | Rate limit exceeded |
| 500 | Internal application error |
| 502 | Upstream connection or service error |
| 504 | Upstream timeout after attempts are exhausted |
| Other upstream 5xx | Upstream server error after retry exhaustion |

Example rate limiting response:

```json
{
  "detail": "Rate limit exceeded"
}
```

Example upstream timeout response:

```json
{
  "detail": "Upstream timeout"
}
```

The current API does not transparently forward all upstream statuses or headers.

For example, an upstream HTTP 404 response may be represented as an HTTP 200 application response with `status_code: 404` in its body.

## Testing

The repository organizes tests into three categories:

| Category | Current Scope |
| --- | --- |
| Unit | Proxy service orchestration with mocked dependencies |
| Integration-oriented | Cache-hit behavior using a mocked cache |
| E2E/API-level | ASGI request handling with an external upstream API |

### Install Test Dependencies

Create a local Python virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install the runtime and test dependencies:

```bash
python -m pip install -r requirements.txt
python -m pip install pydantic-settings pytest pytest-asyncio pytest-mock
```

The additional installation step is required because the current dependency manifest does not declare all imported runtime and testing packages.

### Configure Local Testing

Start only Redis:

```bash
docker compose -f docker/docker-compose.yml up -d redis
```

Ensure that application settings are available through `.env` or environment variables.

When executing tests from the host, use the published Redis port:

```dotenv
APP_NAME=FastAPI Proxy Server
REDIS_URL=redis://localhost:6390/0
TIMEOUT=5
MAX_RETRIES=3
BACKOFF_FACTOR=0.5
```

Use `redis://redis:6379/0` instead when running the application inside the Compose network.

### Run Tests

All tests:

```bash
python -m pytest -v
```

Unit tests:

```bash
python -m pytest tests/unit/ -v
```

Integration-oriented tests:

```bash
python -m pytest tests/integration/ -v
```

API-level tests:

```bash
python -m pytest tests/e2e/ -v
```

### Test Coverage

Optional coverage tooling:

```bash
python -m pip install pytest-cov
python -m pytest --cov=app --cov-report=term-missing
```

No verified coverage percentage is currently published.

### Testing Limitations

The existing integration-oriented tests mock infrastructure dependencies rather than exercising a complete Redis integration.

The API-level test uses HTTPX ASGITransport and depends on a public external API. Its outcome may therefore be affected by external network conditions and Redis state.

The current test suite does not establish production readiness.

Future testing improvements include:

- Deterministic upstream HTTP fixtures.
- Real Redis integration tests.
- Timeout and retry exhaustion tests.
- Concurrent rate limiting tests.
- Cache expiration and cache identity tests.
- Dependency failure tests.
- Container-level smoke tests.
- Automated CI execution.

## Security Considerations

The project is currently intended for trusted local development and engineering experimentation.

### Server-Side Request Forgery

The API accepts a user-controlled URL and initiates a server-side network request.

Pydantic URL validation verifies URL structure but does not establish that the target destination is safe.

The current implementation does not provide a complete SSRF mitigation policy.

Before exposing the service to untrusted users, the application requires:

- A restrictive outbound destination policy.
- Appropriate DNS and destination validation.
- Network-level egress restrictions.
- Explicit redirect handling policies.
- Security tests covering prohibited destinations.

### Authentication and Authorization

The application does not currently implement authentication or authorization.

IP-based rate limiting is not an authentication mechanism.

### Resource Management

The implementation does not currently enforce:

- Maximum upstream response size.
- Global outbound concurrency limits.
- Per-user resource quotas.
- End-to-end request deadlines.

Large responses and slow upstream dependencies may increase resource consumption.

### Logging

Request URLs and processed responses are logged by the application.

Production-oriented logging should avoid recording sensitive query parameters, credentials, personal information, or confidential upstream response content.

### Infrastructure Exposure

The current development configuration publishes Redis to the host and runs Uvicorn with automatic reloading.

Production deployment would require a separate hardened configuration, restricted network access, appropriate secrets management, and operational monitoring.

## Performance Evaluation

The design uses asynchronous network I/O and response caching to explore performance-oriented backend infrastructure patterns.

However, no throughput, latency, or scalability claims are made without reproducible benchmark results.

### Proposed Benchmark Scenarios

| Scenario | Objective |
| --- | --- |
| Cold cache | Measure upstream request and processing overhead |
| Warm cache | Measure cached-response latency |
| Concurrent requests | Evaluate behavior under network-bound workloads |
| Slow upstream | Evaluate timeout and retry behavior |
| Upstream failures | Measure retry amplification and error rates |
| Redis unavailable | Evaluate dependency failure behavior |
| Cache expiration burst | Identify concurrent upstream fetch amplification |

### Metrics to Collect

- Requests per second.
- Median request latency.
- P95 and P99 request latency.
- Error rate.
- HTTP 429 rejection rate.
- Cache hit ratio.
- Upstream request count.
- Retry attempt count.
- CPU and memory utilization.
- Redis operation latency.

Benchmark scenarios should use controlled upstream services, documented hardware, configuration values, and repeatable workloads.

The current per-IP rate limiter must be accounted for when interpreting load test results.

Rejected requests must be distinguished from successfully processed requests.

### Benchmark Status

Reproducible performance benchmarks have not yet been published.

Connection pooling, cache stampede protection, and bounded concurrency are planned performance-related improvements.

## Known Limitations

The following limitations are explicitly tracked as engineering improvement opportunities.

| Area | Current Limitation |
| --- | --- |
| Security | Complete SSRF protection is not implemented |
| Authentication | Requests are unauthenticated |
| HTTP Transport | A new AsyncClient is created for each attempt |
| Retry Policy | No jitter or cumulative deadline; final failed attempt still incurs backoff |
| Rate Limiting | Counter increment and expiration are not atomic |
| Client Identity | IP-based identification has limitations behind proxies or shared networks |
| Cache Identity | Cache keys depend only on the target URL |
| Cache Policy | Upstream HTTP cache directives are not fully respected |
| Concurrent Cache Misses | No cache stampede protection |
| Dependency Failures | Redis failure handling is incomplete |
| Response Size | No explicit upstream response-size limit |
| API Contract | Response schema is not consistently enforced |
| HTTP Semantics | Forwarding is limited to outbound GET requests |
| Observability | No dedicated metrics or distributed tracing |
| Health Checks | No dedicated health or readiness endpoints |
| Testing | External dependencies affect API-level test reproducibility |
| Dependencies | Runtime and testing dependency declarations are incomplete |
| Deployment | Docker Compose configuration is development-oriented |
| CI/CD | No automated CI workflow is currently provided |
| Performance | No reproducible benchmark results are published |

These limitations prevent the current implementation from being classified as production-ready.

## Engineering Roadmap

### Priority 0 — Security and Correctness

- [ ] Implement a restrictive outbound request policy.
- [ ] Correct runtime and development dependency declarations.
- [ ] Provide a documented `.env.example`.
- [ ] Make Redis rate limiting operations atomic.
- [ ] Improve cache identity and cacheability rules.
- [ ] Handle Redis dependency failures explicitly.
- [ ] Align the response schema with actual API behavior.
- [ ] Prevent sensitive data exposure through logs.

### Priority 1 — Reliability and Resource Management

- [ ] Introduce a lifespan-managed shared HTTPX client.
- [ ] Add persistent connection pooling.
- [ ] Improve retry classification and backoff behavior.
- [ ] Introduce randomized retry jitter.
- [ ] Define cumulative request deadlines.
- [ ] Limit upstream response sizes.
- [ ] Add bounded outbound concurrency.
- [ ] Introduce health and readiness endpoints.

### Priority 2 — Testing and Operational Quality

- [ ] Add deterministic upstream HTTP fixtures.
- [ ] Add real Redis integration tests.
- [ ] Expand concurrency and failure-path test coverage.
- [ ] Configure automated linting and test execution.
- [ ] Introduce continuous integration.
- [ ] Add structured logs and operational metrics.
- [ ] Publish reproducible local benchmarks.

### Priority 3 — Infrastructure Evolution

- [ ] Introduce configurable rate limiting strategies.
- [ ] Evaluate cache stampede protection.
- [ ] Evaluate circuit breaking.
- [ ] Explore tenant-aware request policies.
- [ ] Introduce distributed tracing where justified.
- [ ] Create a hardened deployment configuration.

Future architectural decisions should be driven by measured bottlenecks, explicit reliability requirements, and demonstrated use cases rather than unnecessary infrastructure complexity.

## License

See the [LICENSE](LICENSE) file for licensing information.
