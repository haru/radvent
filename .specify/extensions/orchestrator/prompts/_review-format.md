## Review file format

Write the review file (path under Inputs) as one JSON object:

```json
{
  "schema_version": "1",
  "iteration": 2,
  "mode": "extension",
  "findings": [
    {
      "id": "R-1",
      "severity": "high",
      "title": "Short title",
      "description": "What is wrong, why it matters and how to fix it.",
      "location": "path/to/file.py:42",
      "source": "review-extension:errors"
    }
  ],
  "previous": [
    { "id": "R-1", "state": "open" },
    { "id": "R-2", "state": "resolved" }
  ]
}
```

- `iteration` is the iteration number given under Inputs; `mode` is the mode given there.
- `severity` is one of `critical`, `high`, `medium`, `low`, `info`. Use `critical` for bugs, data loss, security problems or missing required behavior; `high` for important defects; `medium` for real but smaller defects; `low` for suggestions and style; `info` for observations. Never leave it out.
- `location` is `path:line` or `null`. `source` says which reviewer found it.
- Finding ids are `R-<number>`.

Carrying findings over (only when a previous review file is listed under Inputs):

- Read the previous review file. Re-check each of its findings with severity `critical`, `high`, `medium` or `unknown` against the current code.
- `previous` is required and must list **every one** of those findings by id, marked `open` (still present) or `resolved` (fixed).
- A finding marked `open` must appear in `findings` again with the **same id**.
- A finding marked `resolved` must not appear in `findings`.
- Genuinely new findings get ids that were never used in any earlier review: number them `{{next_finding_id}}`, then the next numbers in order.
- On the first review, `previous` is an empty list.
