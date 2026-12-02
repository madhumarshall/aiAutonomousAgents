---
name: security-review
description: "Review enterprise designs for identity, authorization, secrets, data protection, trust boundaries, supply chain, agent authority, privacy, abuse, and governance risks."
user-invocable: true
---

# Security Review

## Purpose
Identify exploitable or material governance risks and require actionable
mitigations before readiness.

## Inputs
Architecture, flows, APIs, data classification, identity model, integrations,
agent permissions, deployment, and threat assumptions.

## Outputs
Threat model, findings, severity/confidence, attack paths, trust-boundary map,
controls, residual risk, and verification actions.

## Procedure
1. Enumerate assets, actors, trust boundaries, data flows, and abuse cases.
2. Validate identity, least privilege, separation of duties, and high-impact
   actions.
3. Review secrets, encryption, tenant isolation, retention, and supply chain.
4. Trace agent/tool authority and prompt/content injection paths.
5. Rank by impact and likelihood; require an owner and verification criterion.

## Evaluation Criteria
Traceable attack paths, exploitable impact, least privilege, defense in depth,
privacy, auditability, and control testability.

## Best Practices
Treat autonomous tools as identities. Never place secrets in workspace records.
Verify findings against evidence rather than generic checklists.

## Reference Architectures
Zero trust, threat modeling, policy-as-code, confidential secret stores,
segregation of duties, and auditable human approval.
