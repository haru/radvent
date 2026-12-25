---
title: "Orchestration loop runs in the main Claude Code session"
type: decision
sources: [S001]
updated: 2026-12-18
---

# Orchestration loop runs in the main Claude Code session

The orchestrator is the extension command `speckit.orchestrator.run`, executed in the developer's main Claude Code session as a thin driver. It asks the deterministic helper for the next action, launches one `Agent` sub-agent per phase (with a per-call `model`), and returns results to the helper (S001, R1).

**Why:** only the main session can talk to the developer, which the clarify phase needs; sub-agents get isolated contexts and per-call models; the slash-command entry point meets the single-entry-point goal (S001).

**Rejected alternatives (S001):**
- Spec Kit workflow engine (`specify workflow run`): extensions cannot ship workflows; `gate` steps accept only fixed choices, not free-text clarify answers, and pause without a TTY; steps run as headless `claude -p`, forcing the extension to decide permission skipping; severity and loop-exit logic would still need custom prompts.
- External script launching `claude -p` per phase: no in-session clarify questions, needs headless permission setup, and rebuilds what the `Agent` tool already provides.

See [helper state machine](./helper-state-machine.md) for the deterministic side and [clarify flow](./clarify-flow.md) for the interactive phase.
