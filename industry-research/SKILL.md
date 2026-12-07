---
name: industry-research
description: "Research and summarize dated industry trends, standards, reference architectures, and technology direction for enterprise autonomous systems. Use when the user asks for trends, benchmarks, current patterns, or emerging technology."
user-invocable: true
---

# Industry Research

## Purpose
Provide current, evidence-based industry context without treating trends or
vendor claims as enterprise requirements.

## Inputs
Research question, domain, geography, time window, supplied URLs, known
constraints, and approved access to an external URL/browser capability.

## Outputs
Trend brief, source/date table, confidence and evidence level, applicability,
counterevidence, risks, adoption stages, and a foundry recommendation.

## Procedure
1. Convert the request into a bounded question, domain, and time window.
2. Ask for authorization before accessing external URLs or current research.
3. Select primary standards, official guidance, reputable research, and vendor
   material as separate evidence classes.
4. Verify publication dates and distinguish established practice, emerging
   practice, experiment, and prediction.
5. Compare multiple sources and record conflicts or unsupported claims.
6. Assess applicability against the project's goals, constraints, risk, and
   existing architecture before recommending adoption.
7. Do not replace discovery with market research or hardcode a current product.

## Evaluation Criteria
Source quality, freshness, evidence diversity, neutrality, applicability,
traceability, and separation of fact from recommendation.

## Best Practices
Prefer dated citations and direct source links. Label vendor influence. Avoid
presenting popularity as proof of fit. Recheck time-sensitive conclusions.

## Reference Architectures
Technology radar, evidence hierarchy, adoption lifecycle, architecture fitness
functions, and reversible proof-of-concept evaluation.
