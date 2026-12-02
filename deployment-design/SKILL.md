---
name: deployment-design
description: "Design environment, cloud, Kubernetes, serverless, infrastructure, release, configuration, secret, migration, rollback, and disaster recovery strategies."
user-invocable: true
---

# Deployment Design

## Purpose
Create a safe, repeatable deployment and runtime strategy aligned with
enterprise operational constraints.

## Inputs
Architecture, NFRs, environments, platform standards, compliance, network
constraints, availability, and release practices.

## Outputs
Topology, environment matrix, CI/CD strategy, infrastructure approach,
configuration/secret model, rollout, rollback, migration, DR, and runbook.

## Procedure
1. Map runtime units to ownership and boundaries.
2. Reuse approved enterprise platforms where evidence supports it.
3. Separate config from secrets and immutable artifacts from environment state.
4. Define rollout, health, rollback, migration, and recovery decision points.
5. Test repeatability and disaster recovery assumptions.

## Evaluation Criteria
Repeatability, security, resilience, recoverability, portability, cost, and
operational fit.

## Best Practices
Prefer reversible releases and declarative infrastructure. Do not hardcode a
provider where an enterprise platform abstraction is available.

## Reference Architectures
Blue-green, canary, progressive delivery, GitOps, immutable artifacts,
infrastructure as code, and multi-region recovery.
