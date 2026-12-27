# Contributing

Contributions should preserve the project's architectural boundaries and established development workflow.

## Branch Strategy

- `main`: approved releases.
- `dev`: integrated development.
- `feat/*`: new capabilities.
- `fix/*`: defect corrections.
- `FPS-*`: architectural and functional epics.

Create development branches from the current dev baseline.

## Pull Requests

A pull request should describe the objective, affected components, architectural impact, validation results, and known limitations.

Avoid unrelated changes within a single bug-fix or feature branch.

## Quality Requirements

Changes must preserve application contracts, avoid unnecessary framework coupling, and provide appropriate regression evidence.

Independent QA review and maintainer approval are required before merging.

## Commit Messages

Use descriptive commit messages following the Conventional Commits style where practical.

Examples:

- `fix(redis): preserve atomic rate-limit counters`
- `feat(deployment): provide portable Docker environment`
- `docs: update architecture and setup guides`

## Security

Never commit credentials, private configuration, database dumps, or sensitive application logs.