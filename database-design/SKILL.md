---
name: database-design
description: "Design enterprise data models, ownership, integrity, schemas, migrations, retention, access, consistency, performance, and recovery from business and system evidence."
user-invocable: true
---

# Database Design

## Purpose
Map business concepts to governed data ownership and storage that supports
integrity, scale, audit, and operational recovery.

## Inputs
Domain entities, workflows, APIs, existing DDL/migrations, volumes, query
patterns, retention, residency, and recovery objectives.

## Outputs
Logical and physical models, ownership matrix, keys, constraints, indexes,
partitioning approach, migration plan, retention policy, and recovery design.

## Procedure
1. Confirm business identity and lifecycle.
2. Assign authoritative ownership and consistency requirements.
3. Model invariants and transaction boundaries.
4. Derive access patterns and capacity from evidence.
5. Plan reversible migration, backfill, validation, retention, and restore.

## Evaluation Criteria
Integrity, query fit, scalability, security, recoverability, evolution safety,
and ownership clarity.

## Best Practices
Do not equate normalization or denormalization with quality; choose from
invariants and access patterns. Avoid destructive migrations without rollback.

## Reference Architectures
Transactional databases, event stores, analytical stores, CDC, polyglot
persistence, schema versioning, and dual-write avoidance.
