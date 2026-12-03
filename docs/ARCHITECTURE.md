# Executable Foundry Architecture

## Runtime Flow

```text
natural-language task
        |
        v
registry validation
        |
        v
planner -> selected skills -> execution plan
        |
        v
orchestrator -> specialized agent -> skill + tool
        |                    |             |
        |                    |             +-> policy and workspace boundary
        |                    +-> structured result
        v
dependency state -> recovery -> evaluation -> report
```

## Modules

| Module | Responsibility |
|---|---|
| `core/planner.py` | Intent matching, project identity, task decomposition and dependencies |
| `core/orchestrator.py` | Sequential/parallel execution, references, recovery, verification and reporting |
| `core/safety.py` | Workspace path boundary, permission approval, secret redaction and command policy |
| `agents/specialists.py` | Collaboration interfaces for discovery, Java, architecture, review, research and reports |
| `skills/implemented.py` | Executable implementation of every registered skill |
| `tools/` | Validated filesystem, command, Java, Git, HTTP, data and report contracts |
| `models/` | Provider-independent requests/responses and six provider adapters |
| `memory/sqlite.py` | Conversation, short-term task, long-term knowledge, step and history persistence |
| `mcp/client.py` | Inactive-by-default stdio MCP discovery and calls |

## Agent Collaboration

Agents do not share an unrestricted global prompt. They exchange:

- execution step ID
- project identity
- selected skill
- bounded tool result
- prior step references
- task-relevant persistent context
- permission status
- verification state

An agent may use only its declared skills and tools. The orchestrator avoids
creating extra agents when one specialist can perform multiple related steps.

## Planning and Recovery

Java tasks demonstrate dependency-aware recovery:

```text
discover -----> security
   |             ^
compile -------> safe fixes -> tests -> evaluation -> report
dependencies ----^
```

Compile and dependency inspection can run in parallel. A failed compile remains
evidence; an approved safe fix is followed by a retest. The failure becomes
`recovered` only after the verification step succeeds.

## Context and Memory

The model-facing context is a bounded slice of:

- current task
- recent project conversation
- relevant persistent knowledge
- previous task status
- selected skill output

Raw repositories and documents are not inserted wholesale. Tool output is
bounded by file, line, byte and command-output limits.

## Safety Boundaries

1. Every path resolves below the authorized workspace.
2. Commands are direct argument arrays, never evaluated by a shell.
3. Executables and build goals use allowlists.
4. Network access is opt-in.
5. Source and report writes require write approval.
6. MCP calls require command/network/external approval and active configuration.
7. API keys are environment references.
8. Persistence rejects common private-key and token patterns.

## Evaluation Gate

The execution result records security, scalability, reliability,
maintainability, cost, observability, enterprise readiness and governance.
Errors, approval blocks and unsupported operations remain explicit. A report is
not evidence that an external integration or real provider call succeeded.

## Extending the Platform

To add a tool:

1. Implement `BaseTool`.
2. Register it in `ToolRegistry`.
3. Add the same ID and contract to `registries/tools.json`.
4. Add tests for validation, permissions, success and failure.

To add a skill:

1. Implement an `ExecutableSkill`.
2. Register it in `SkillRegistry`.
3. Add metadata to `registries/skills.json`.
4. Add a matching skill adapter/documentation file.
5. Add activation and behavior tests.

To add a provider:

1. Implement `ModelProvider` or extend `HTTPJSONProvider`.
2. Register it with `register_provider`.
3. Add environment/config metadata.
4. Test payload, parsing, retry and credential failure with mocks.
