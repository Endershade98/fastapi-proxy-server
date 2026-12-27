# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Added

- Portable Docker Compose deployment with FastAPI, Celery, Redis, PostgreSQL, and MongoDB.
- MongoDB application-user initialization.
- Environment configuration template.
- Dedicated persistent database volumes.
- Infrastructure health checks and startup dependencies.
- Independent Redis QA environment.
- Continuous integration workflows for static analysis, regression testing, and Docker image validation.
- Architecture, configuration, deployment, and development documentation.
- Contribution and security guidelines.

### Changed

- Standardized the container runtime on Python 3.12.
- Configured application containers to run as a non-root user.
- Moved the application Compose configuration to the repository root.
- Removed application source bind mounts from the default deployment.
- Separated Redis application, broker, and result-backend databases.
- Restricted host-facing API access to the loopback interface.
- Updated the project README and consolidated technical documentation.

### Fixed

- Application entrypoint compatibility.
- Rate-limit dependency wiring.
- Celery task-reader application contract.
- Redis counter atomicity.
- HTTP resource ownership.
- Infrastructure resource cleanup and event serialization.
- TestClient lifecycle management.
- Missing required deployment configuration validation.
- Obsolete QA Compose configuration.
- Incomplete CI Docker build configuration.

### Security

- Documented credential management requirements.
- Restricted database access to the application Compose network.
- Documented the trusted-local-environment deployment restriction.
- Public-facing deployment remains unsupported pending application-level security improvements.