# Enterprise Autonomous System Foundry

A provider-neutral workspace for turning enterprise information into verified
enterprise understanding, knowledge graphs, architecture, and implementation
roadmaps.

Open this folder with `copilot`, `claude`, or `codex`. The shared controller is
`AGENTS.md`; provider files are thin pointers only.

## What It Does

This workspace acts as an Enterprise AI Architect and Autonomous System Foundry.
Given a business goal and enterprise artifacts, it:

1. Starts with discovery and identifies missing evidence.
2. Extracts entities, terminology, workflows, policies, approvals, systems,
   APIs, data, and dependencies.
3. Builds an evidence-linked knowledge graph and company glossary.
4. Designs business, system, agent, integration, data, security, deployment,
   and monitoring architecture.
5. Reviews and evaluates the result for enterprise readiness.
6. Produces an implementation roadmap without requiring code generation first.
7. Researches bounded, current industry trends with dated sources when external
   access is explicitly approved.

It is a documentation and agent-instruction workspace. It does not install a
custom AI runtime, shell, terminal, chat application, or command parser.

## Quick Start

Run one provider at a time from PowerShell:

```powershell
Set-Location 'C:\Agents\aiAutonomousAgentsCreation'
copilot
```

To use Claude Code instead:

```powershell
Set-Location 'C:\Agents\aiAutonomousAgentsCreation'
claude
```

To use Codex CLI instead:

```powershell
Set-Location 'C:\Agents\aiAutonomousAgentsCreation'
codex
```

Start the CLI only after the terminal is in the workspace folder. Do not run
these three commands together.

### Git Bash

Use the Windows drive syntax used by Git Bash:

```bash
cd /c/Agents/aiAutonomousAgentsCreation
copilot
```

To launch Claude Code or Codex CLI, run only the matching line after changing
directory:

```bash
claude
```

```bash
codex
```

### Ubuntu or WSL

For a Windows workspace accessed from Ubuntu/WSL, use the `/mnt/c` path:

```bash
cd /mnt/c/Agents/aiAutonomousAgentsCreation
copilot
```

Or replace `copilot` with `claude` or `codex`.

```bash
cd /mnt/c/Agents/aiAutonomousAgentsCreation
claude
```

```bash
cd /mnt/c/Agents/aiAutonomousAgentsCreation
codex
```

The CLI must be installed and authenticated in the environment where it is
launched. A Windows installation is not automatically available inside WSL,
and a WSL installation is not automatically available in Git Bash.

## First Session

Paste a goal such as:

```text
Build a Customer Onboarding autonomous system. First discover what information
and artifacts are missing. Do not design or generate code yet.
```

Or provide existing evidence:

```text
Analyze the files in the approved input folder. Begin with discovery, build
the business glossary and knowledge graph, and ask only blocking questions.
```

The first result should be an evidence inventory, gaps, assumptions, and a
clarification request when required.

## First Use

1. Add authorized artifacts under `inputs/`, or provide approved paths/URLs.
2. Describe the business outcome and known constraints.
3. The foundry starts with discovery and identifies missing evidence.
4. Review the resulting model before design or code generation.

See `inputs/README.md` for artifact placement and ready-to-use prompts.

## Common Requests

Use short, outcome-focused prompts:

```text
Discover this ATS platform from the available repository and documents.
```

```text
Analyze the customer onboarding workflow and identify approval chains,
decision points, integrations, and data flows.
```

```text
Build the enterprise knowledge graph and update the business glossary.
```

```text
Design an autonomous testing platform using the approved enterprise model.
Do not generate implementation code until the architecture review passes.
```

```text
Evaluate the proposed architecture for security, scalability, reliability,
maintainability, cost, observability, enterprise readiness, and governance.
```

```text
Recommend the minimum tools, skills, and MCPs needed for this task. Keep
everything else inactive.
```

## Shortcuts and Command Syntax

Provider CLIs do not share one universal shortcut language.

| Syntax | Meaning |
|---|---|
| `PS C:\...>` | The PowerShell prompt shown by the terminal. Do not type it. |
| `$` | A Bash-style prompt indicator used in documentation. Do not type the leading `$`; PowerShell variable syntax is separate. |
| `Set-Location ...` | PowerShell command used before launching a provider. |
| `cd /c/...` | Git Bash path for a Windows drive. |
| `cd /mnt/c/...` | Ubuntu/WSL path for a Windows drive. |
| `/` | Provider slash-command prefix, not a workspace requirement. Type `/help` inside a provider CLI to see commands supported by that version. |
| `/help` | The safest way to discover provider-specific shortcuts. |
| Plain English | The provider-independent interface for this workspace and the recommended way to request work. |
| `@AGENTS.md` | A Claude adapter import inside `CLAUDE.md`; it is not a command users need to type. |
| Skill name | A capability such as `security-review`. Ask for the capability in plain English; do not assume every provider exposes it as a slash command. |

Do not enter a dollar sign at the start of copied Bash commands. The `$` shown
in Unix documentation normally represents the shell prompt, not part of the
command. In PowerShell, `$` can begin a variable, so examples here only use it
as a prompt indicator when explicitly labeled as such.

Example:

```powershell
Set-Location 'C:\Agents\aiAutonomousAgentsCreation'
```

Not:

```text
$ Set-Location 'C:\Agents\aiAutonomousAgentsCreation'
```

Slash commands may expose provider features, but workspace skills are selected
from `registries/skills.json` and should be invoked by task and context rather
than by assuming they are globally loaded.

## Recommended Workflow

Use this sequence:

1. `Discover`: inventory available evidence and blockers.
2. `Analyze`: extract the enterprise model and knowledge graph.
3. `Clarify`: answer only material questions.
4. `Design`: create agent and enterprise architecture.
5. `Review`: challenge traceability, boundaries, failures, and controls.
6. `Evaluate`: apply the eight-dimension readiness gate.
7. `Generate`: create the approved roadmap or implementation strategy.
8. `Improve`: persist reusable lessons and reconcile new evidence.

You can ask the provider to stop at any phase:

```text
Complete discovery only. Do not continue to design.
```

## Capability and MCP Use

The workspace controls activation:

- Skills come from `registries/skills.json`.
- Tools come from `registries/tools.json`.
- MCPs come from `registries/mcps.json`.
- Workflows come from `registries/workflows.json`.
- Domain packs come from `registries/domains.json`.
- Current task activation is recorded in `registries/active.json`.

Ask for external access explicitly when needed:

```text
Use the workspace-registered GitHub MCP for repository example/repository.
Keep all other MCPs inactive.
```

Do not assume a global provider MCP, tool, prompt, or skill is available. It must
first be explicitly registered in this workspace and authorized for the task.

## Workspace Contract

- Discovery always precedes generation.
- Registries control capability activation.
- Skills and domain packs load on demand.
- Global capabilities remain inactive unless explicitly registered and enabled.
- Knowledge, terminology, and memory persist independently of code.
- Every substantial output receives an enterprise readiness evaluation.

## Layout

- `registries/`: five capability registries and the active selection
- `skills/`: load-on-demand specialist procedures
- `workflows/`: explicit lifecycle phases
- `domains/`: domain terminology, ontology, workflows, and patterns
- `knowledge/`: graphs, terminology, workflows, and artifact provenance
- `memory/`: durable project, architecture, decision, and lesson records
- `schemas/`: persistence contracts
- `templates/`: reusable output structures
- `inputs/`: approved project artifacts supplied by the user

The default `registries/active.json` has no active MCP and no loaded specialist
skill.

## Where Results Are Stored

- Project state: `memory/projects/`
- Architecture decisions: `memory/decisions/`
- Reusable lessons: `memory/lessons/`
- Enterprise graph: `knowledge/graphs/enterprise-graph.json`
- Business glossary and synonyms: `knowledge/terminology/`
- Artifact provenance: `knowledge/artifacts/`
- Workflow maps: `knowledge/workflows/`

The workspace updates existing records when evidence changes and avoids
duplicating memory. Secrets, credentials, raw conversations, and transient
logs must not be stored.

## Troubleshooting

| Problem | Action |
|---|---|
| Provider command is not found | Install or sign in to that CLI first, then reopen PowerShell. |
| Workspace behavior did not load | Confirm the terminal current directory with `Get-Location`. It must be the workspace path. |
| Too much context is loaded | Ask: "Rebuild a task-scoped context pack and load only the required skill and workflow metadata." |
| An MCP is unexpectedly active | Deactivate it and keep `registries/active.json` aligned with the task. |
| The provider invents facts | Ask it to mark the claim as assumption or unknown and provide the source ID. |
| The provider begins coding too early | Say: "Stop implementation. Return to the discovery phase and list blocking evidence gaps." |
