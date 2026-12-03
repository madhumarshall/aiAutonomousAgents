# Enterprise Autonomous System Foundry

A working, provider-neutral autonomous agent platform for enterprise discovery,
analysis, Java/project execution, architecture design, evaluation and reporting.
The workspace can still be used from Copilot, Claude Code or Codex, and it also
provides its own non-chat execution CLI.

## Use It With the AI Agent

Open this folder in Copilot, Claude Code or Codex and give the business task in
plain English. Do not type `foundry run`, permission flags, build commands or
slash commands. The host agent reads `AGENTS.md`, invokes the runtime internally,
performs safe discovery, and asks only when a real approval is required.

Example:

```text
Build an autonomous customer support system from the documents in inputs/customer-support.
Inspect the existing repository, identify missing information, design the agents and
architecture, implement the approved solution, test it, and generate the final report.
```

Another example:

```text
Analyze the Java repository in inputs/order-service, fix compilation errors after
approval, run tests, and report what changed.
```

The agent may ask for missing artifacts or one grouped approval. It should not
return a command list for you to execute when it can perform the work itself.

Manual CLI examples later in this README are for installation, debugging and
direct automation only; they are not the normal user workflow.

## What Is Implemented

- Dependency-aware task planning and multi-step execution
- Sequential and parallel step execution
- Specialized discovery, Java, architecture, review, research and reporting agents
- 14 executable registered skills
- 20 validated filesystem, command, Java, HTTP, data and report tools
- OpenAI, Anthropic, Gemini, Groq, Hugging Face and Ollama provider adapters
- Runtime model switching and token-usage capture
- SQLite conversation, short-term task, knowledge, step and history persistence
- Explicit workspace read/write/command/network/external-write permissions
- Human approval for source, command, network and external operations
- Bounded retry, timeout, context limiting and secret redaction
- Inactive-by-default MCP contracts and stdio MCP client
- Real Java/Maven discovery, dependency inspection, compile, safe-fix, retest
  and report workflow

## Install for the Host Runtime

Python 3.11 or newer is required. From PowerShell:

```powershell
Set-Location 'C:\Agents\aiAutonomousAgentsCreation'
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
```

Git Bash:

```bash
cd /c/Agents/aiAutonomousAgentsCreation
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -e .
```

Ubuntu/WSL:

```bash
cd /mnt/c/Agents/aiAutonomousAgentsCreation
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

The editable install provides the `foundry` command. It has no runtime package
dependencies beyond Python's standard library. Provider/model services and
Maven/Gradle/Git are external prerequisites only when those capabilities are
used.

## Quick Start

Discover all executable tools and skills:

```powershell
foundry tools
foundry skills
foundry providers
```

Create a plan without changing files or running commands:

```powershell
foundry plan "Analyze the Java project and identify compilation errors" --target "examples\broken-java-project"
```

Run an approved Java workflow:

```powershell
foundry run "Analyze my Java project, identify compilation errors, inspect dependencies, suggest fixes and generate a report." `
  --target "examples\broken-java-project" `
  --apply-fixes `
  --approve-command `
  --approve-write `
  --approve-network `
  --project-id java-demo
```

In Git Bash or Ubuntu, use one command line with `/`-style paths:

```bash
foundry run "Analyze my Java project and generate a report" \
  --target examples/broken-java-project \
  --apply-fixes \
  --approve-command \
  --approve-write \
  --approve-network
```

Without `--approve-command`, build commands stop with `needs-approval`. Without
`--approve-network`, dependency resolution stops. Without `--approve-write`,
source fixes and reports stop before modification. Add
`--interactive` to approve only the permissions requested during the run.

## Acceptance Demonstration

The included project initially demonstrates a missing Java `List` import. The
autonomous run:

1. Selects the Java specialist.
2. Inspects sources and detects Maven.
3. Runs dependency analysis and compilation in parallel.
4. Captures the compiler diagnostic.
5. Requests write approval through the permission gate.
6. Adds only a supported missing import and records a backup.
7. Runs Maven tests.
8. Performs a security review and evaluation.
9. Generates `.runtime/reports/java-demo.md`.

The platform does not modify source before `--approve-write` or interactive
approval. The compiler failure is marked `recovered` only after a successful
retest.

## General Tasks

The same orchestration path supports different tasks:

```powershell
foundry run "Analyze this repository and design a secure API integration" --target "."
foundry run "Extract approval chains and workflows from the available documents" --target "inputs"
foundry plan "Design an autonomous support system" --target "inputs\support"
foundry run "Review security and monitoring readiness" --target "."
```

Registry triggers select relevant skills. The planner falls back to discovery,
business analysis and system design if the task has no stronger match.

## Model Providers

Copy the non-secret configuration example:

```powershell
Copy-Item config\providers.example.json config\providers.json
```

Never put API keys in that file. Use environment variables:

```powershell
$t = Read-Host 'OpenAI API key' -MaskInput
[Environment]::SetEnvironmentVariable('OPENAI_API_KEY', $t, 'User')
Remove-Variable t
```

Equivalent supported variables:

- `OPENAI_API_KEY`
- `ANTHROPIC_API_KEY`
- `GEMINI_API_KEY`
- `GROQ_API_KEY`
- `HUGGINGFACE_API_KEY`
- Ollama requires no API key

Use a provider only when configured:

```powershell
foundry ask "Compare tool calling for enterprise agents" --provider openai --approve-network
foundry run "Design an autonomous support workflow" --provider anthropic --model your-model --approve-network
```

The deterministic planner continues to work without any provider credentials.
When a provider is requested, credentials, network failures and provider errors
are explicit. Usage is recorded when a provider returns token accounting.

## Memory and Continuity

Runtime state is stored in `.runtime/state.sqlite3`. It separates:

- conversation messages
- short-term task entries
- persistent project knowledge
- execution steps
- action history

Use a stable `--project-id` to continue related work:

```powershell
foundry run "Analyze the API" --target "." --project-id customer-platform
foundry history customer-platform
```

Secrets, private keys and bearer credentials are rejected by the persistence
layer or redacted in metadata.

## Tools and Permissions

`registries/tools.json` and `foundry tools --json` must remain aligned. Every
registered tool has a contract, validator, permission, execution status and
implementation.

Permissions:

- `read`: automatic inside the workspace
- `write`: `--approve-write` or interactive approval
- `command`: `--approve-command` or interactive approval
- `network`: `--approve-network` or interactive approval
- `external-write`: `--approve-external-write`

Commands execute without a shell and are allowlisted. File operations cannot
escape the workspace. HTTP tools allow GET/HEAD by default. Destructive source
or external operations always require explicit authority.

## MCP Integrations

Copy `config/mcp.example.json` to `config/mcp.json`, configure only the needed
server and keep `"active": false` until authorized.

```powershell
foundry mcp list
foundry mcp connect github --approve-command
foundry mcp call github search_repositories '{"q":"agent framework"}' --approve-command --approve-network --approve-external-write
```

MCP servers are not automatically installed or started. They require the
corresponding executable, credentials, network access and explicit authorization.
No integration is reported as working until it is tested in its environment.

## Native Host CLIs

The architecture and skills remain usable from Copilot, Claude Code and Codex:

```bash
cd /c/Agents/aiAutonomousAgentsCreation
copilot
```

```bash
claude
```

```bash
codex
```

Those adapters load `AGENTS.md`. For executable orchestration, ask the host to
run the workspace `foundry` commands rather than assuming its global tools.
Provider-specific files contain no duplicated logic.

## Tests

```powershell
python -m unittest discover -s tests -v
python -m compileall -q src
```

Tests use temporary workspaces and mock providers. No real API credential is
required. The Java acceptance scenario additionally requires Maven and Java.

## Architecture and Reference

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- [registries/](registries/)
- [skills/](skills/)
- [src/foundry/](src/foundry/)
- [config/](config/)
- [schemas/](schemas/)

## Current Limitations

- Model responses are model-assisted skill selection, not an unrestricted
  autonomous code generator.
- Java safe fixes are intentionally conservative; unsupported compiler errors
  remain reported rather than guessed.
- PDF/DOCX/PPTX/XLSX/Visio parsing and enterprise application connectors require
  separately authorized MCPs or input conversion to text/CSV/OpenAPI/JSON.
- External MCPs, providers and URLs are inactive until configured and approved.
- Production deployment, continuous scheduling and unattended external actions
  are outside a local task execution.
