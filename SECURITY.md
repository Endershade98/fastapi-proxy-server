# Security Policy

## Supported Deployment Scope

The current development release is intended for trusted local environments.

Public-facing deployment is not supported.

## Known Security Limitations

The proxy accepts user-supplied upstream URLs.

Comprehensive SSRF protection, destination validation, authentication, authorization, and traffic inspection are planned for future milestones.

Do not expose the service to untrusted users or networks.

## Configuration

Replace all example credentials before starting the environment.

Keep the `.env` file outside version control.

Do not publish database ports unless required by a controlled development environment.

## Reporting Vulnerabilities

Report security issues privately to the repository maintainer using GitHub private vulnerability reporting, if enabled.

If private reporting is unavailable, contact the maintainer to arrange a private reporting channel before disclosing sensitive technical details.

Avoid publishing credentials, exploit details, or sensitive operational data in public issues.