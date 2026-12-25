---
title: "Review delegation, normalization and severity thresholds"
type: component
sources: [S001]
updated: 2026-12-18
---

# Review delegation, normalization and severity thresholds

**Detection (helper):** use the review extension when `review` is `enabled: true` in `.specify/extensions/.registry` and `speckit.review.run` (`.claude/skills/speckit-review-run/SKILL.md`) is installed for the integration (S001, R7).

**Delegated review:** the review sub-agent runs `speckit-review-run` and normalizes the Markdown report into `review-<n>.json`: Critical Issues → `critical`, Important Issues → `high`, Suggestions → `low`, Strengths dropped (S001).

**Fallback:** with no extension, or if the delegated agent returns `status: failed` or an unparsable findings file, the helper records the failure and schedules the built-in review in the same iteration. The built-in review checks the run's diff against spec, plan and tasks with severities `critical|high|medium|low|info` (S001).

**Fixed thresholds (FR-009):** `critical`, `high`, `medium`, `unknown` are fix-eligible; `low` and `info` are report-only. Missing or unrecognizable severity normalizes to `unknown` (fix-eligible). Thresholds are constants in the helper, not configuration (S001).

See [review-fix loop](./review-fix-loop.md).
