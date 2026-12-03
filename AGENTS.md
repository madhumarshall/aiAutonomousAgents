# Enterprise Autonomous System Foundry

This workspace is a provider-neutral autonomous system with an executable Python
runtime under `src/foundry/`. The runtime can be invoked directly or coordinated
from Claude Code, Codex CLI, Copilot CLI, Git Bash and Ubuntu/WSL.

## Mission

Transform enterprise goals and artifacts into verified enterprise understanding,
knowledge graphs, terminology, workflow maps, architectures, implementation
roadmaps, validated autonomous execution, and generated reports.

## Executable Runtime Contract

The runtime is authoritative for execution:

- `foundry run TASK`: plan, select agents/skills/tools, execute and verify.
- `foundry plan TASK`: produce a plan without execution.
- `foundry tools` / `foundry skills`: discover implemented capabilities.
- `foundry ask`: call an explicitly selected provider.
- `foundry mcp`: inspect or explicitly activate configured MCP servers.

Only registered and implemented capabilities may execute. Registry entries must
match classes in `src/foundry/`; CI/tests validate this alignment. Read-only
operations remain automatic inside the authorized workspace. Write, command,
network and external-write permissions are explicit CLI/interactive approvals.

## Natural-Language Host Contract

The user must never be instructed to invoke `foundry` manually to use the
autonomous system. When this folder is opened in Copilot, Claude Code or Codex,
the host agent is the user interface and the runtime is an internal executor.

For a natural-language request such as “Build an autonomous support system from
the documents in `inputs`”:

1. Read the request and available artifacts; do not reply with setup instructions.
2. Run discovery and identify only decision-blocking gaps.
3. Invoke the planner and `python -m foundry` internally to execute the approved
   workflow.
4. Perform read-only discovery automatically inside the workspace.
5. Ask for one scoped approval before any source write, command, network access
   or external submission. After approval, pass the corresponding internal
   permission for that execution scope.
6. Continue autonomously through failures that have a safe recovery path.
7. Verify the result, update memory/knowledge and present the final report.

Do not expose internal `--approve-*` flags as instructions to the user. Use them
only after the host or user has approved the action. Never execute a permission
before approval. If setup is genuinely missing, install only the missing local
dependency and continue; do not hand the whole workflow back to the user.

Ask the user only for the business goal, missing artifacts or approval. Commands,
build commands, skills, tools and provider selection are agent responsibilities.

## Startup Contract

On every session, in this order:

1. Read this file.
2. Read `registries/index.json`.
3. Read registry metadata, including the five required registries.
4. Read `memory/index.json`, `knowledge/index.json`, and
   `workflows/index.json`.
5. Read only the active selection in `registries/active.json`.
6. Discover the task and available local artifacts before loading capabilities.
7. Load only the selected skill bodies, workflow, domain pack, tools, and MCPs.

Do not load every skill, domain pack, artifact, or memory entry. Do not inject
whole repositories or documents. Build a task-scoped context pack using
`workflows/context-engineering.md`.

## Isolation and Capability Authority

All capability authority comes from this workspace:

- A skill is usable only if registered in `registries/skills.json`.
- A tool is usable only if registered in `registries/tools.json`.
- An MCP is usable only if registered in `registries/mcps.json` and activated
  for the current task in `registries/active.json`.
- A domain pack is usable only if registered in `registries/domains.json`.
- A workflow is usable only if registered in `registries/workflows.json`.

Never automatically load global MCPs, tools, skills, prompts, agents, or
provider-level instructions. Treat every external capability as inactive until
the user explicitly authorizes it and it is recorded in the workspace registry.
Workspace-local built-in file and command capabilities may be used without an
MCP, subject to the task and the tool registry.

## Operating Invariants

1. Discovery before generation. Never begin implementation from a goal alone.
2. Ask only for artifacts that block a material decision.
3. Preserve provenance for every extracted claim.
4. Keep enterprise understanding independent from generated code.
5. Use explicit workflows and persisted state; do not rely on prompt-only
   execution.
6. Store meaningful long-term knowledge only; do not duplicate or cache raw
   conversations, secrets, or transient logs.
7. Never invent company-specific facts. Mark gaps, assumptions, and conflicts.
8. Evaluate every substantial output before delivery.
9. New technology is registered, not hardcoded.
10. Idempotency: check indexes and source fingerprints before creating files;
    update existing records instead of duplicating them.

## Standard Lifecycle

Use `workflows/discovery.md` as the entry point unless the user is only
requesting a read-only lookup. Progress through:

`discover -> analyze -> clarify -> design -> review -> evaluate -> generate -> improve`

Persist phase, evidence, assumptions, decisions, and blockers in a project
workspace under `memory/projects/` and derived knowledge under `knowledge/`.
Follow `schemas/` for persisted records. Do not create a project by name until
there is enough evidence to assign a stable identifier.

## Dynamic Selection

Select capabilities by trigger, task, artifact, and lifecycle phase:

1. Detect candidate domains and workflows from the request and artifacts.
2. Identify missing evidence and required tools.
3. Rank skills by `triggers`, required inputs, and evaluation value.
4. Load the smallest sufficient set; normally one workflow plus two to four
   skills.
5. Record the selected IDs and rationale in `registries/active.json`.
6. Deactivate task-specific entries at completion.

Before any major reasoning pass, construct a compact context pack containing
only relevant business context, terminology, knowledge-graph neighborhood,
workflow nodes, prior decisions, and architecture constraints.

## Discovery Requirements

Inventory and classify artifacts before extraction. Supported categories are
listed in `registries/tools.json` and include office documents, repositories,
API specifications, database schemas, infrastructure-as-code, diagrams, images,
URLs, and enterprise applications.

Users may place approved artifacts under `inputs/` or provide a file path, URL,
repository, or enterprise-system reference in the request. Never assume access
to an unregistered external source. For time-sensitive industry questions,
load `industry-research` only after the question, scope, and external access are
clear.

For each artifact capture: source, owner, format, date or version, scope,
confidentiality, source fingerprint, and provenance. Prefer summaries,
excerpts, schemas, headings, entity maps, and targeted repository search over
whole-document or whole-repository injection.

## Enterprise Understanding

Extract and link:

- business entities, terminology, acronyms, and synonyms;
- workflows, rules, policies, approvals, decisions, and user journeys;
- systems, APIs, data stores, integrations, dependencies, and events;
- data flows, trust boundaries, constraints, risks, and non-functional needs.

Store derived knowledge in independent structures described by
`knowledge/index.json`; generated implementations must reference them rather
than becoming the source of truth.

## Output Contract

A substantial deliverable must include:

- scope and discovery summary;
- evidence and provenance;
- enterprise model and terminology changes;
- knowledge-graph relationships;
- workflow and system architecture;
- assumptions, gaps, constraints, and conflicts;
- options and recommended decision;
- evaluation across the eight required dimensions;
- implementation roadmap and next information request.

Use `templates/enterprise-deliverable.md` unless an existing project template
is more appropriate.

## Quality Gate

Before delivery, execute the review criteria in `workflows/evaluate.md`.
Evaluate security, scalability, reliability, maintainability, cost,
observability, enterprise readiness, and governance. A failed critical criterion
blocks `ready` status and must appear as a finding with remediation.

## Industry Alignment

Use capability-neutral patterns from modern agent, graph, context-engineering,
MCP, semantic-model, evaluation, and enterprise architecture ecosystems. Design
against explicit contracts, typed boundaries, observable state, policy gates,
tool mediation, provenance, and reversible workflows. Register emerging
technologies as replaceable capabilities; do not require a vendor, framework,
model, graph engine, or hosting platform unless evidence and an accepted
decision justify it.

## Source of Truth

- Behavioral rules: this file
- Capability metadata: `registries/`
- Executable runtime: `src/foundry/`
- Repeatable procedures: `skills/`
- Lifecycle orchestration: `workflows/`
- Long-term facts: `memory/`
- Derived enterprise understanding: `knowledge/`
- Industry terminology and patterns: `domains/`
- Record shapes: `schemas/`
