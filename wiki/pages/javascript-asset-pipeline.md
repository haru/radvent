---
title: JavaScript and CSS Asset Pipeline
type: component
sources: [S010, S011, S012, S017, S021, S050, S051]
updated: 2026-12-25
---

# JavaScript and CSS Asset Pipeline

Detail layer under [Views and Frontend](./views-and-frontend.md)'s dual
Sprockets/esbuild summary — see that page for the general templating and
styling picture.

## JS entry point

`app/javascript/application.js` wires up: MDB UI Kit (ES module import with
custom re-init, see below), Turbo + ActiveStorage, FontAwesome, the Stimulus
controller manifest, and a listener on `[data-dismiss="alert"]` clicks for
Devise alert dismissal (S010).

## MDB / Turbo lifecycle gotcha

MDB components need manual re-initialization after Turbo swaps in new
content, or dynamically-loaded forms (item editor, comment forms) render
unstyled. A `mdbInputUpdate` helper finds all `.form-outline` elements and
calls `new mdb.Input(el).init()` / `.update()`, bound to `turbo:load` and
`turbo:render` (S010).

## Stimulus controllers

The controller list and how controllers are registered are on
[Stimulus Controllers](./stimulus-controllers.md) (split out at the 600-word
threshold) (S050).

## CSS pipeline

`postcss-cli` processes `app/javascript/stylesheets/application.css` with
`postcss-import`, `postcss-flexbugs-fixes`, and `postcss-preset-env` (stage 3
+ Autoprefixer) (S010). That manifest imports MDB UI Kit, EasyMDE styles, and
Simple-DataTables styles (S010). Since EasyMDE's CSS is vendored (not
directly editable), Dark-mode support for it is added as after-the-fact
overrides in `application.scss`'s `dark-theme-styles` mixin rather than
edited in place — see
[Dark Theme — Full-App Color Coverage](./dark-theme-full-coverage.md#easymde-editor)
(S017). SCSS partials of note in
`app/assets/stylesheets/partials/`: `users.scss` (fixes a Bootstrap 4 → 5
close-button regression in Devise alerts), `comments.scss` / `likes.scss`
(interaction layout), `advent_calendar_items.scss` (calendar grid) (S010).

## Image upload flow

`editor_controller`'s `_uploadImage`: client-side checks a 10MB size limit
and a JPEG/PNG/GIF/WebP whitelist before sending, and fails if the form has no
`item[advent_calendar_item_id]` field, which is sent with the file (S051); reads the CSRF token from
the document's meta tags; `fetch`-POSTs to `AttachmentsController#create`,
which stores the file via CarrierWave's `ImageUploader` and returns JSON with
`image_url`; the client inserts that as Markdown image syntax at the cursor
(S010). See [Domain Model](./domain-model.md) for the `Attachment` model.

The entry point is EasyMDE's `upload-image` toolbar button. While an upload
runs, the button is disabled and gets a `loading` class, by wrapping
`imageUploadFunction` after the editor is built. Server error messages are
passed to EasyMDE's error callback (S051). This is the move specified by
feature `002-easymde-editor`; see
[EasyMDE Editor Migration](./easymde-editor-migration.md) (S011).

Feature `003-image-file-upload` specifies that button's behavior in detail:
a spinner shown and the button disabled for the duration of the upload;
upload gated by the same `edit_permission?` check used elsewhere (see
[Authorization](./authorization.md)), while viewing an uploaded
image's URL was unrestricted then (since superseded: see
[Protected Image Serving](./protected-image-serving.md), S021). Decision record in
[Toolbar Image Upload — UX and Access Control](./image-upload-toolbar-button.md)
(S012).
