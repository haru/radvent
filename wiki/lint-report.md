# Wiki Lint Report — 2026-12-25

Scope: full pass, 39 pages, 52 sources (S001–S052). Claims marked "code" were
checked against the working tree on 2026-12-25.

| # | Check | Severity | Page | Finding | Suggested fix |
|---|-------|----------|------|---------|---------------|
| 1 | contradictions | semantic | devise-views-format-conversion.md | Open `⚠ Flag` on the planned ERB→HAML conversion. Code: apart from `registrations/edit`, the views under `app/views/devise` are still ERB, so the plan's conversion is not in place | decide whether it is dropped, then record that and remove the flag |
| 2 | citations | semantic | devise-views-format-conversion.md | The flag states what the user asked, and says itself that it has no source ID (`require_citations` is true) | put the constraint in a repo document and ingest it, or remove the claim |
| 3 | stale | semantic | board-delete-id-confirmation.md, entry-page-view-article-button.md | "No JS unit-test or system-test infrastructure exists" / "No system-spec infrastructure exists"; Playwright E2E exists since S038 | reword as true at the time of the feature |
| 4 | stale | semantic | configuration.md | Asks whether `Constants::YEAR` etc. are still read. Code: no `Constants::` reference in `app`, `lib` or `config` | ingest `config/initializers/constants.rb`; record that they are unused |
| 5 | citations | semantic | user-event-item-authorization.md | "Also added after review: slot `date` must be present and within 1..31 …" has no source ID | cite the source, likely S027 |
| 6 | stale | semantic | board-delete-id-confirmation.md, theme-switch.md, dark-theme-full-coverage.md, devise-views-format-conversion.md | `updated` (2026-09-16/17) is older than 90 days | re-check against code and re-ingest if changed |
| 7 | schema | structural | my-posts-listing.md | 609 words including frontmatter, over the 600-word cap | split, or trim on the next ingest |

No findings: `index-drift`, `orphans`, and no broken relative link. No page is older than a
re-ingest of its own sources. (`![image](URL)` in
image-upload-toolbar-button.md is example syntax, not a link.)
