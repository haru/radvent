---
title: "Configuration format and per-phase model selection"
type: decision
sources: [S001]
updated: 2026-12-18
---

# Configuration format and per-phase model selection

Config is YAML at `.specify/extensions/orchestrator/orchestrator-config.yml`, declared via `provides.config` with `config-template.yml` (S001, R4). The helper parses only a restricted YAML subset (two-level scalar mappings, comments, quoted strings) with a small built-in parser; anything outside it is a validation error with a line number. PyYAML is not stdlib, so it is not required; JSON was rejected (no comments, off-convention) (S001).

Defaults are not hard-coded: they live in `extension.yml` under `defaults:` (S001).

Model values are the `Agent` tool aliases `opus`, `sonnet`, `haiku`, `fable`, or `inherit` (no `model` parameter; the session model is used). The supported list is `defaults.supported_models` in `extension.yml`. Invalid values are rejected before any phase starts, naming the phase key and value (S001, R5).

See [helper](./helper-state-machine.md).
