---
title: Views and Frontend
type: component
sources: [S005, S010, S011, S015, S017, S019, S031, S034, S042, S051]
updated: 2026-12-25
---

# Views and Frontend

Progressive enhancement: server-rendered HAML, Turbo for navigation, Stimulus
for interactivity, SCSS/MDB for styling (S005).

## Templating

All views are HAML (S005). Two layouts (also see
[Controllers and Routing](./controllers-and-routing.md)):
- `application` (`app/views/layouts/application.html.haml`) — head metadata,
  CSRF tags, navbar; child views inject content via `content_for` slots
  (`:jumbotron`, `:content`) rather than full-page rendering (S005).
- `admin` — management screens.

UI strings go through Rails i18n helpers (e.g. `t('menu.sign_in')`)
throughout — hardcoded strings won't localize (S005). See
[Tech Stack](./tech-stack.md) for the locale-detection mechanism.

## JavaScript

Dual asset pipeline: Sprockets handles legacy assets, esbuild
(`node esbuild.config.mjs`) handles modern JS modules — requires care around
asset precedence and bundling order (S005). Build output bundles into
`application_pack.css` and `application.js` (S005).

Libraries: Turbo (fast transitions/partial DOM updates), Stimulus (primary
client-side controller framework, e.g. the `navbar-dropdown` controller for
the user-menu dropdown), MDB (Material Design for Bootstrap components),
EasyMDE (Markdown editor), PostCSS with autoprefixing (S005). Full entry
point, Stimulus controller registry, the MDB/Turbo re-init gotcha, and the
image-upload flow are in
[JavaScript and CSS Asset Pipeline](./javascript-asset-pipeline.md) (S010).

## Styling

SCSS manifest at `app/assets/stylesheets/application.scss`, with
component partials under `app/assets/stylesheets/partials/` (e.g.
`items.scss`) (S005). Theming uses CSS custom properties (`--main-bg-color`,
`--top-menu-bg-color`, etc.), switched via a `data-theme` attribute rendered
server-side on `<html>` and updated instantly on selection by
`theme_controller` (S005) (S015). A manual Light/Dark/System picker on My
Page persists the choice on the user account; the System option keeps the
`prefers-color-scheme` media query as its fallback, so it stays behaviorally
identical to the previous automatic OS-driven switching. CSS variable values
themselves are unchanged. See [Manual Theme Selection](./theme-switch.md)
for the full decision record (S015).

**Follow-up**: feature `008-fix-dark-theme` extends this same variable/mixin
system to close remaining hardcoded-color gaps (tables, comments, footer,
nav dropdown, Markdown rendering, EasyMDE) — see
[Dark Theme — Full-App Color Coverage](./dark-theme-full-coverage.md) (S017).

## Item authoring UI

The editor is EasyMDE: preview, side-by-side, fullscreen and image upload are
its own toolbar buttons, and the preview is rendered client-side with `marked`
and sanitized with `DOMPurify` (S051). This replaced the custom preview pane
and file-select UI under feature `002-easymde-editor` (S011); see
[EasyMDE Editor Migration](./easymde-editor-migration.md).

## Notable UI patterns

- `.event-card` elements show a progress bar for slot-completion status on
  welcome/board views (S005).
- Jumbotron and board-detail content adapt to the board's visibility
  (public/protected/private) (S005).
- The board show view's "other boards" listing (feature `009-board-list`)
  wraps its list area in a Turbo Frame and paginates via a plain in-frame
  "load more" link — no Stimulus controller or custom `fetch` code — see
  [Other Boards Listing](./other-boards-listing.md) (S019).
- On the entry information page, a published article's author gets a "View"
  button instead of "Edit" — see
  [Entry Page View-Article Button](./entry-page-view-article-button.md) (S031).
- The navbar trail "TOP / board / event" links article, slot and event pages
  back to the calendar via a layout-only `@breadcrumb_event` — see
  [Navbar Breadcrumb](./navbar-breadcrumb.md) (S034).
- My Page is tabbed (account settings / my posts) using mdb-ui-kit Tab — see
  [My Posts Listing](./my-posts-listing.md) (S042).

See [Domain Model](./domain-model.md) for the underlying entities and
[Controllers and Routing](./controllers-and-routing.md) for how layouts are
selected server-side.
