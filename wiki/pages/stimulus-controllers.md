---
title: Stimulus Controllers
type: component
sources: [S010, S013, S015, S040, S050, S051]
updated: 2026-12-25
---

# Stimulus Controllers

Split from [JavaScript and CSS Asset Pipeline](./javascript-asset-pipeline.md).

## Registration

`app/javascript/controllers/index.js` imports each controller class and calls
`application.register('<identifier>', Class)` for it, one by one. A new
controller therefore needs both an import and a `register` line there.
Identifiers are kebab-case and drop the `_controller` suffix, e.g.
`board-delete-confirmation` (S050).

## Controllers

| Controller | Purpose |
|-----------|---------|
| `markdown_controller` | Renders Markdown via `marked` + `DOMPurify`; triggers `hljs.highlightBlock` for code blocks (S010) |
| `comment_controller` | Renders comments; uses a `rendered` data-attribute flag so Markdown is converted exactly once, preventing double-render (S010) |
| `editor_controller` | Manages the EasyMDE instance; its `_uploadImage` function handles image uploads — see [image upload flow](./javascript-asset-pipeline.md#image-upload-flow) (S010). `submitPreview` POSTs the title, body, slot id and CSRF token to the button's preview URL in a new tab (S051) |
| `datatable_controller` | Initializes `simple-datatables` for admin list views (search/sort) (S010) |
| `popover_controller` | MDB Popover lifecycle — init on `connect`, dispose on `disconnect` (S010) |
| `navbar_dropdown_controller` | Mobile/desktop dropdown state; closes on outside click (S010) |
| `board_delete_confirmation_controller` | Disables the board-delete submit button until the typed board ID matches the target board's ID in real time (S013) |
| `member_search_controller` | Debounced, abortable candidate search for the member form — see [Board Member Search](board-member-search.md) (S040) |
| `theme_controller` | Feature `007-theme-switch`: applies the picked theme to `data-theme` immediately, `fetch`-PATCHes `theme_path`, and rolls back on failure — see [Manual Theme Selection](./theme-switch.md) (S015) |
| `comment_form_controller` | Registered as `comment-form` (S050) |
