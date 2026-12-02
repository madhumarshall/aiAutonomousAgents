# Provider Adapters

AGENTS.md is the shared behavioral source of truth. Provider adapters contain
only pointers and isolation constraints.

| Provider | Entry point |
|---|---|
| Claude Code | `CLAUDE.md` |
| Codex CLI | `AGENTS.md` |
| Copilot CLI | `AGENTS.md` and `.github/copilot-instructions.md` |

Capabilities are activated from workspace registries. No adapter lists global
capabilities or grants providers access to global MCP servers.
