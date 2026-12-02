---
name: monitoring-design
description: "Design enterprise observability, SLOs, logs, metrics, traces, audits, dashboards, alerts, business telemetry, agent evaluation, and incident response."
user-invocable: true
---

# Monitoring Design

## Purpose
Make system, workflow, and agent behavior observable, diagnosable, and
governable in production.

## Inputs
Architecture, workflows, SLAs, failure modes, identities, data
classifications, agent actions, and operations ownership.

## Outputs
Telemetry model, SLOs/SLIs, dashboards, alert policy, trace/correlation plan,
audit events, incident runbooks, and cost controls.

## Procedure
1. Define user and business outcomes before infrastructure metrics.
2. Assign correlation, causation, and audit identifiers.
3. Instrument dependency, queue, workflow, and agent state transitions.
4. Alert on actionable symptoms with explicit ownership and runbooks.
5. Set cardinality, sampling, retention, and privacy boundaries.

## Evaluation Criteria
Detectability, diagnosability, actionability, correlation, privacy, cost, and
coverage of critical business failures.

## Best Practices
Keep sensitive content out of telemetry. Monitor agent decisions and tool
effects separately. Suppress duplicate and non-actionable alerts.

## Reference Architectures
Open telemetry models, SLO monitoring, distributed tracing, audit pipelines,
business observability, and incident management.
