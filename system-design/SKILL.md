---
name: system-design
description: "Design enterprise system architecture, boundaries, component responsibilities, non-functional requirements, resilience, governance, and implementation options."
user-invocable: true
---

# System Design

## Purpose
Derive a system architecture that satisfies business workflows and enterprise
constraints without prematurely selecting implementation technology.

## Inputs
Business and workflow models, current systems, integrations, data model,
non-functional needs, and constraints.

## Outputs
Context/container/component views, boundary catalog, architecture decisions,
trade-offs, risks, quality-attribute scenarios, and roadmap.

## Procedure
1. Define system and trust boundaries.
2. Place responsibilities and data ownership.
3. Evaluate synchronous, asynchronous, batch, and human interaction paths.
4. Design failure, security, scale, recovery, and operability behavior.
5. Compare at least two viable approaches when material trade-offs exist.

## Evaluation Criteria
Requirement traceability, cohesion, loose coupling, resilience, operability,
security, scalability, cost, and governance.

## Best Practices
Use technology-independent architecture before product selection. Record
decisions with consequences and revisit triggers.

## Reference Architectures
Modular monoliths, event-driven systems, service-oriented boundaries, CQRS
where justified, and zero-trust enterprise integration.
