---
title: "Clarify phase: ask, answer, record"
type: component
sources: [S001]
updated: 2026-12-18
---

# Clarify phase: ask, answer, record

Clarify runs in three steps, all sub-agents using the `clarify` model (S001, R6):
1. **clarify-ask** sub-agent applies `speckit-clarify`'s ambiguity taxonomy in questions-only mode and writes `clarify-questions.json`: at most 5 questions, each with options, a recommended answer and a rationale. It does not edit the spec.
2. **Main session** asks the developer one question at a time via `AskUserQuestion`, recommended option first and labelled "(Recommended)", with "Other" for free text. Ambiguous answers are re-asked. Answers go to `clarify-answers.json`. Falls back to plain chat if `AskUserQuestion` is unavailable. The driver never answers on the developer's behalf.
3. **clarify-record** sub-agent writes answers into the spec under `## Clarifications / ### Session <date>`, updates affected sections, removes resolved markers, and notes whether the recommendation was adopted.

If no questions are produced, a "no clarification needed" note is recorded. Splitting ask and record avoids passing conversation history to sub-agents; `SendMessage` continuation was rejected as environment-dependent and blurring isolation (S001).

See [driver decision](./driver-in-main-session.md).
