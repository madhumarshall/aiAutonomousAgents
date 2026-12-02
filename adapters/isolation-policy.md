# Workspace Isolation Policy

The workspace cannot declare an external CLI's personal settings. Therefore it
enforces isolation behaviorally at the instruction and registry boundary:

1. Agents must ignore undisclosed global capabilities during task selection.
2. A capability that is absent from a workspace registry is unavailable.
3. Registered capabilities remain inactive unless task-relevant and selected.
4. Provider-specific files do not import or enumerate global capability sets.
5. Access to a sensitive external system requires explicit authorization and
   an active registry entry.
6. File-based memory and knowledge are authoritative unless a workspace MCP is
   explicitly activated.

Operators may additionally disable personal/global MCPs in their chosen CLI
configuration. No workspace file changes global CLI settings.
