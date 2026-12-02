---
name: enterprise-discovery
description: "Discover enterprise artifacts, systems, stakeholders, constraints, and evidence gaps before analysis or generation. Use for a new goal, repository, URL, document, diagram, API, schema, or existing application."
user-invocable: true
---

# Enterprise Discovery

## Purpose
Establish the evidence boundary, scope, provenance, missing information, and
next discovery action before any solution is designed.

## Inputs
Business goal, supplied artifacts, named systems, repositories, URLs, users,
constraints, and prior project state.

## Procedure
1. Run `workflows/discovery.md`.
2. Classify artifacts and identify owners, versions, confidentiality, and scope.
3. Record each source in an artifact inventory with a source fingerprint.
4. Extract headings, schemas, interfaces, entities, and process indicators.
5. Separate observed facts, inferred relationships, assumptions, and unknowns.
6. Identify the smallest artifact request that resolves the highest-value gap.
7. Select the next phase only when discovery has enough evidence.

## Outputs
Artifact inventory, stakeholder map, evidence map, initial entity/system
inventory, constraints, assumptions, conflicts, and focused clarification list.

## Evaluation Criteria
Provenance coverage, gap relevance, duplicate avoidance, scope clarity, and
absence of invented enterprise facts.

## Best Practices
Prefer targeted extraction. Never dump whole repositories or documents into
context. Do not request artifacts that cannot change a decision.

## Reference Architectures
Evidence-led discovery, source-to-claim lineage, staged knowledge ingestion,
and human-in-the-loop artifact authorization.
