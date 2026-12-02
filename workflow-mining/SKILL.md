---
name: workflow-mining
description: "Mine workflows, approval chains, decision points, exceptions, handoffs, user journeys, and SLAs from documents, systems, tickets, and observed process evidence."
user-invocable: true
---

# Workflow Mining

## Purpose
Build evidence-backed process and journey models without assuming an idealized
workflow.

## Inputs
Process documentation, tickets, logs, UI flows, policy rules, screenshots,
interviews, diagrams, and API events.

## Outputs
Workflow map, state transitions, actor/handoff map, approval chain, decision
table, exception paths, user journey, and SLA/control inventory.

## Procedure
1. Identify start, end, actors, objects, states, events, and outcomes.
2. Capture normal, alternate, exception, compensation, and manual paths.
3. Derive approvals and decisions only from supporting evidence.
4. Record timing, volume, ownership, and system boundaries where known.
5. Validate reachability and terminal states.

## Evaluation Criteria
State completeness, evidence coverage, exception handling, handoff clarity,
and decision traceability.

## Best Practices
Model one workflow object explicitly; avoid combining unrelated processes.
Represent ambiguity as a branch to clarify, not a guessed transition.

## Reference Architectures
BPMN-inspired models, event-state graphs, saga/compensation patterns, and
human approval gates.
