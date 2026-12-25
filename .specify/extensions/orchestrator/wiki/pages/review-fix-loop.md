---
title: "Review and fix loop"
type: component
sources: [S001]
updated: 2026-12-18
---

# Review and fix loop

`max_fix_iterations` (default 2, integer 0–10) counts **fix passes** (S001, R8). Flow: review₁ → [fix₁ → review₂ → … → fixₙ → reviewₙ₊₁]. The loop stops at the first review with no fix-eligible findings or after N fix passes. N=0 means one review and no fixes.

Each re-review receives the previous findings file and must reuse the same finding IDs for remaining findings and mark each previous finding `resolved` or `open`; the helper rejects a re-review that omits a previous ID (S001). Matching in the review agent, not fuzzy text matching in the helper, keeps IDs stable so the summary can state what was fixed.

Final classification (S001): `fixed` (fix-eligible earlier, resolved later), `unresolved` (fix-eligible and still `open` in the last review; any one makes the run `incomplete`, FR-011), `reported` (`low`/`info`, summary only).

See [review delegation](./review-delegation-and-severity.md) and [analyze phase](./analyze-phase.md).
