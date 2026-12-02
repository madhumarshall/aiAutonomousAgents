---
name: api-design
description: "Design versioned enterprise APIs, OpenAPI contracts, resources, operations, errors, pagination, identity, authorization, idempotency, and compatibility."
user-invocable: true
---

# API Design

## Purpose
Create discoverable, secure, evolvable interfaces tied to business capabilities
and explicit data contracts.

## Inputs
Domain model, consumers, workflows, existing OpenAPI/Swagger, identities,
classification, and non-functional requirements.

## Outputs
API inventory, resource/operation model, OpenAPI strategy, schemas, examples,
error catalog, authorization matrix, and compatibility policy.

## Procedure
1. Identify consumers and operations before choosing paths.
2. Define canonical identifiers, ownership, and state transitions.
3. Specify validation, pagination, filtering, errors, and concurrency controls.
4. Design authentication, authorization, audit, and sensitive field handling.
5. Add versioning, deprecation, contract tests, and change governance.

## Evaluation Criteria
Domain alignment, consistency, backward compatibility, security, usability,
completeness, and testability.

## Best Practices
Do not expose database tables as public APIs. Use stable problem details and
idempotency keys for retryable commands.

## Reference Architectures
Resource APIs, command APIs, asynchronous APIs, BFF patterns, contract-first
development, and API lifecycle governance.
