---
name: agent-design
description: "Design bounded autonomous agents, orchestration, authority, tools, state, handoffs, human approvals, evaluation, and failure recovery for enterprise automation."
user-invocable: true
---

# Agent Design

## Purpose
Convert approved workflows and decisions into governed agent roles with bounded
authority and observable execution.

## Inputs
Workflow model, policies, architecture constraints, tools, risk levels,
identity model, and desired autonomy.

## Outputs
Agent catalog, responsibilities, context contracts, tool permissions, state
model, handoffs, approval boundaries, failure behavior, and evaluation plan.

## Procedure
1. Decompose by accountability, not arbitrary prompt count.
2. Assign explicit read/write authority and irreversible-action controls.
3. Define inputs, outputs, state, memory, termination, and timeout behavior.
4. Add human approval for high-impact or ambiguous decisions.
5. Design idempotent retries and safe recovery.
6. Connect each autonomous action to an evaluation and audit event.

## Evaluation Criteria
Bounded authority, determinism where required, observability, recoverability,
tool minimization, and human override.

## Best Practices
Use deterministic workflows for irreversible sequencing and probabilistic
reasoning only where uncertainty provides value.

## Reference Architectures
Supervisor-worker orchestration, graph workflows, tool mediation, policy
engines, event-driven agents, and explicit human gates.
