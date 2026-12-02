# Discovery Workflow

## Entry Conditions
A new business goal, artifact set, repository, URL, diagram, system, or project
question is present.

## State
Create or reuse one project record in `memory/projects/`. Assign a stable ID
from the goal and evidence. Record phase as `discovery`.

## Procedure
1. Restate the desired enterprise outcome and in-scope decision.
2. Inventory only currently available artifacts and classify their formats.
3. Record source, owner, version/date, confidentiality, fingerprint, and scope.
4. Load the smallest relevant domain and enterprise-discovery skill metadata.
5. Extract headings, entities, systems, terminology, interfaces, and workflow
   indicators with source locations.
6. Build an evidence map using observed fact, inference, assumption, conflict,
   and unknown.
7. Assess gaps by impact: blocker, design material, implementation detail, or
   non-blocking.
8. Request the minimum evidence needed for blocker gaps.

## Exit Gate
Proceed when scope is stable and either:
- the target analysis is supportable, or
- remaining gaps are explicitly accepted and non-blocking.

## Outputs and Persistence
Update project memory, `knowledge/artifacts/`, terminology, graph metadata, and
the focused clarification queue. Set active workflow to `analyze` or `clarify`.
