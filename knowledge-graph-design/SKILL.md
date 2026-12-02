---
name: knowledge-graph-design
description: "Design and evolve enterprise knowledge graphs, ontologies, entity identities, relationships, provenance, and graph validation. Use for connected enterprise understanding."
user-invocable: true
---

# Knowledge Graph Design

## Purpose
Create a queryable enterprise model that preserves identity, relationship
semantics, evidence, confidence, and temporal validity.

## Inputs
Extracted entities, terminology, systems, APIs, documents, workflows,
policies, and integrations.

## Outputs
Ontology, entity catalog, relationship catalog, provenance model, graph
constraints, quality report, and graph query examples.

## Procedure
1. Define identity rules and reusable entity types.
2. Use directional, business-meaningful relationships.
3. Link every material node and edge to source evidence.
4. Separate current facts from historical and inferred facts.
5. Validate dangling edges, duplicate identities, and relationship cardinality.

## Evaluation Criteria
Identity consistency, semantic clarity, provenance, traversability, and
confidence handling.

## Best Practices
Prefer a small governed ontology before broad taxonomy. Preserve unknown and
conflicting claims instead of overwriting them.

## Reference Architectures
Property graphs, RDF-style provenance, entity resolution, ontology layering,
and temporal knowledge graphs.
