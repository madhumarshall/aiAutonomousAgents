---
name: evaluation-design
description: "Design enterprise output, architecture, agent, workflow, and implementation evaluation with measurable acceptance criteria, test datasets, baselines, and release gates."
user-invocable: true
---

# Evaluation Design

## Purpose
Turn quality and risk expectations into repeatable, evidence-based acceptance
criteria and release gates.

## Inputs
Requirements, model, architecture, workflows, agent behaviors, risks, and
enterprise quality objectives.

## Outputs
Evaluation dimensions, test matrix, fixtures, baselines, rubrics, thresholds,
failure taxonomy, experiment plan, and readiness recommendation.

## Procedure
1. Define success and unacceptable failure per requirement.
2. Select deterministic checks, sampled review, and statistical evaluations.
3. Separate model quality from workflow, policy, integration, and system quality.
4. Include negative, adversarial, stale, conflicting, and missing-data cases.
5. Record baseline, threshold, owner, frequency, and evidence.

## Evaluation Criteria
Measurability, representativeness, repeatability, failure coverage, traceability,
and governance.

## Best Practices
Never use the generation method as its only evaluator. Keep golden cases
redacted and versioned. Block on critical risk, not aggregate scores alone.

## Reference Architectures
Layered evaluation, test harnesses, red-teaming, canarying, control planes, and
quality scorecards.
