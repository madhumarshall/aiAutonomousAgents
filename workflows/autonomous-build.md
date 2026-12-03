# Autonomous Build Workflow

## Entry
Accept a natural-language business goal, approved artifacts, repository path or
URL. The host agent runs this workflow without requiring the user to operate the
Python runtime directly.

## Procedure
1. Reuse `discover -> analyze -> clarify` to establish evidenced scope.
2. Derive a stable project identity and retrieve relevant memory.
3. Build an internal execution plan through the runtime planner.
4. Select the fewest sufficient skills, tools and specialist agents.
5. Execute safe read-only and analysis steps automatically.
6. Batch and request approval only for scoped writes, build commands, external
   access or source modification.
7. After approval, execute, observe and recover from bounded failures.
8. Re-plan only when evidence invalidates the current plan.
9. Run security and eight-dimension evaluation.
10. Generate the implementation, tests and final report.
11. Persist reusable decisions, lessons and implementation history.

## Approval Batching
Ask once for a set of actions when they share a project, target and consequence.
Do not ask the user to type command flags. Translate approval into internal
runtime permissions.

## Exit
Return the verified outcome, generated artifacts, changed systems, test evidence,
remaining blockers and the single next action. Do not return CLI instructions as
the primary response.
