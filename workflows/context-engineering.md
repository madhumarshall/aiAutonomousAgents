# Context Engineering Workflow

## Purpose
Construct the smallest task-relevant context pack before major reasoning.

## Gather
Select only relevant:

- business goal, scope, actors, constraints, and success measures;
- graph neighborhood for named entities and systems;
- workflow states, decisions, policies, and approvals;
- terminology, acronyms, and synonym mappings;
- prior architecture decisions and rejected alternatives;
- implementation history and reusable lessons;
- artifact excerpts with source locations.

## Procedure
1. Start from the task and named project/subjects.
2. Traverse at most the useful graph neighborhood; do not ingest the full graph.
3. Rank facts by task relevance, recency, authority, and confidence.
4. Deduplicate facts and prefer canonical terminology.
5. Remove raw documents, secrets, unrelated code, and stale assumptions.
6. Include provenance for material facts and explicitly mark conflicts.
7. Record selected source IDs in the project phase record.
8. Enforce a context budget by summarizing lower-value items.

## Context Pack Shape
Objective, current phase, selected facts, constraints, terminology, graph
neighborhood, workflows, decisions, assumptions, and evidence references.
