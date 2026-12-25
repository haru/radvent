---
title: "Analyze phase and its single auto-fix"
type: component
sources: [S001]
updated: 2026-12-18
---

# Analyze phase and its single auto-fix

The analyze sub-agent runs read-only `speckit-analyze` and normalizes its findings table into `analysis.json`, keeping severities `CRITICAL|HIGH|MEDIUM|LOW` (S001, R9). If at least one `CRITICAL` finding exists, the helper schedules exactly one **analyze-fix** sub-agent, which edits spec, plan and tasks from `analysis.json`. Analyze is **not** re-run (FR-019). With no critical findings the run proceeds to implement. All findings and applied fixes go in the summary (FR-015) (S001).

Contrast with the [review-fix loop](./review-fix-loop.md), which iterates.
