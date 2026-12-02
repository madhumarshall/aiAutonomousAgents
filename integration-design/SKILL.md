---
name: integration-design
description: "Design APIs, events, connectors, data synchronization, contracts, ownership, retries, idempotency, reconciliation, and enterprise integration boundaries."
user-invocable: true
---

# Integration Design

## Purpose
Model reliable interactions among enterprise systems while preserving
ownership, compatibility, and traceability.

## Inputs
System inventory, interfaces, schemas, workflows, data classifications, SLAs,
and enterprise connectivity constraints.

## Outputs
Integration catalog, context and sequence diagrams, contract strategy, event
taxonomy, data ownership, error/retry policy, and reconciliation design.

## Procedure
1. Select interaction style from consistency and latency needs.
2. Identify source of truth and data lineage.
3. Define versioning, idempotency, correlation, and replay behavior.
4. Add timeout, retry, dead-letter, rate-limit, and manual recovery controls.
5. Specify security, audit, and data residency per connection.

## Evaluation Criteria
Contract clarity, ownership, failure containment, compatibility,
observability, security, and operational recovery.

## Best Practices
Do not create point-to-point coupling by default. Prefer governed contracts and
asynchronous decoupling when eventual consistency is acceptable.

## Reference Architectures
API gateway, event backbone, orchestration, choreography, CDC, connector
frameworks, and anti-corruption layers.
