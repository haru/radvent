# Source Registry

Append-only IDs (S001, S002…). Dedup key: normalized path or URL.
Sources are immutable inputs — the wiki never edits them.

| ID | Source | Type | First ingested | Last ingested | Pages touched |
|----|--------|------|----------------|---------------|---------------|
| S001 | README.md | file | 2026-08-14 | 2026-08-14 | tech-stack.md, domain-model.md, project-origin.md, development-setup.md, docker-deployment.md |
| S002 | https://deepwiki.com/haru/radvent/1-radvent-overview | url | 2026-08-14 | 2026-08-14 | tech-stack.md, domain-model.md |
| S003 | https://deepwiki.com/haru/radvent/2-core-data-model | url | 2026-08-14 | 2026-08-14 | domain-model.md |
| S004 | https://deepwiki.com/haru/radvent/3-controllers-and-routing | url | 2026-08-14 | 2026-08-14 | controllers-and-routing.md, domain-model.md |
| S005 | https://deepwiki.com/haru/radvent/4-views-and-frontend | url | 2026-08-14 | 2026-08-14 | views-and-frontend.md, tech-stack.md |
| S006 | https://deepwiki.com/haru/radvent/5-testing | url | 2026-08-14 | 2026-08-14 | development-setup.md, domain-model.md |
| S007 | https://deepwiki.com/haru/radvent/1.2-configuration-reference | url | 2026-08-14 | 2026-08-14 | configuration.md, docker-deployment.md, development-setup.md |
| S008 | https://deepwiki.com/haru/radvent/2.4-user-model-and-authentication | url | 2026-08-14 | 2026-08-14 | domain-model.md, tech-stack.md |
| S009 | specs/001-user-boards/spec.md | feature-artifact | 2026-08-14 | 2026-08-14 | user-boards-feature.md, domain-model.md, controllers-and-routing.md |
| S010 | https://deepwiki.com/haru/radvent/4.3-javascript-and-css-asset-pipeline | url | 2026-08-14 | 2026-08-14 | javascript-asset-pipeline.md, views-and-frontend.md, domain-model.md |
| S011 | specs/002-easymde-editor/spec.md | feature-artifact | 2026-08-14 | 2026-08-14 | easymde-editor-migration.md, views-and-frontend.md, javascript-asset-pipeline.md |
| S012 | specs/003-image-file-upload/spec.md | feature-artifact | 2026-08-14 | 2026-08-14 | image-upload-toolbar-button.md, javascript-asset-pipeline.md, domain-model.md, easymde-editor-migration.md |
| S013 | specs/006-board-delete-id-confirm/research.md | feature-artifact | 2026-09-16 | 2026-09-16 | board-delete-id-confirmation.md, domain-model.md, controllers-and-routing.md, javascript-asset-pipeline.md |
| S014 | specs/006-board-delete-id-confirm/plan.md (decision sections) | feature-artifact | 2026-09-16 | 2026-09-16 | board-delete-id-confirmation.md |
| S015 | specs/007-theme-switch/research.md | feature-artifact | 2026-09-16 | 2026-09-16 | theme-switch.md, domain-model.md, controllers-and-routing.md, views-and-frontend.md, javascript-asset-pipeline.md |
| S016 | specs/007-theme-switch/plan.md (decision sections) | feature-artifact | 2026-09-16 | 2026-09-16 | theme-switch.md |
| S017 | specs/008-fix-dark-theme/research.md | feature-artifact | 2026-09-17 | 2026-09-17 | dark-theme-full-coverage.md, devise-views-format-conversion.md, views-and-frontend.md, javascript-asset-pipeline.md, theme-switch.md |
| S018 | specs/008-fix-dark-theme/plan.md (decision sections) | feature-artifact | 2026-09-17 | 2026-09-17 | dark-theme-full-coverage.md |
| S019 | specs/009-board-list/research.md | feature-artifact | 2026-09-18 | 2026-09-18 | other-boards-listing.md, domain-model.md, controllers-and-routing.md, views-and-frontend.md |
| S020 | specs/009-board-list/plan.md (decision sections) | feature-artifact | 2026-09-18 | 2026-09-18 | other-boards-listing.md |
| S021 | specs/010-board-image-access-control/research.md | feature-artifact | 2026-10-24 | 2026-10-24 | protected-image-serving.md, authorization.md, image-upload-toolbar-button.md, configuration.md, docker-deployment.md, javascript-asset-pipeline.md |
| S022 | specs/010-board-image-access-control/plan.md (summary) | feature-artifact | 2026-10-24 | 2026-10-24 | protected-image-serving.md |
| S023 | docs/adr/0007-serve-new-images-through-authorized-endpoint.md | file | 2026-10-24 | 2026-10-24 | protected-image-serving.md, authorization.md, configuration.md, docker-deployment.md, domain-model.md, controllers-and-routing.md |
| S024 | specs/011-private-board-content-visibility/research.md | feature-artifact | 2026-10-24 | 2026-10-24 | show-page-visibility.md, authorization.md, controllers-and-routing.md, protected-image-serving.md |
| S025 | specs/011-private-board-content-visibility/plan.md (decision sections) | feature-artifact | 2026-10-24 | 2026-10-24 | show-page-visibility.md |
| S026 | specs/012-comment-authorization/research.md | feature-artifact | 2026-10-24 | 2026-10-24 | comment-authorization.md, authorization.md, controllers-and-routing.md |
| S027 | specs/013-user-event-item-authorization/research.md | feature-artifact | 2026-10-24 | 2026-10-24 | user-event-item-authorization.md, authorization.md |
| S028 | specs/014-preview-email-exposure/research.md | feature-artifact | 2026-10-24 | 2026-10-24 | article-preview-authorization.md, password-reset-account-hiding.md, likes-hardening.md, configuration.md, user-event-item-authorization.md, authorization.md, controllers-and-routing.md, controller-groups.md |
| S029 | specs/015-env-log-event-collision/research.md | feature-artifact | 2026-10-24 | 2026-10-24 | event-addressing-by-board.md, startup-log-secret-hygiene.md, controllers-and-routing.md, authorization.md, user-event-item-authorization.md, docker-deployment.md, domain-model.md |
| S030 | specs/015-env-log-event-collision/plan.md (summary) | feature-artifact | 2026-10-24 | 2026-10-24 | event-addressing-by-board.md, startup-log-secret-hygiene.md |
| S031 | specs/017-post-edit-view-link/research.md | feature-artifact | 2026-10-25 | 2026-10-25 | entry-page-view-article-button.md, views-and-frontend.md, show-page-visibility.md |
| S032 | specs/018-restrict-item-info-access/research.md | feature-artifact | 2026-10-25 | 2026-10-25 | slot-info-page-access.md, show-page-visibility.md, authorization.md, controller-groups.md, controllers-and-routing.md |
| S033 | docs/adr/0010-restrict-slot-info-page-to-author-and-admin.md | file | 2026-10-25 | 2026-10-25 | slot-info-page-access.md, show-page-visibility.md, authorization.md, controller-groups.md, controllers-and-routing.md |
| S034 | specs/019-breadcrumb-event/research.md | feature-artifact | 2026-10-25 | 2026-10-25 | navbar-breadcrumb.md, views-and-frontend.md, show-page-visibility.md |
| S035 | specs/020-auth-rate-limit-lockout/research.md | feature-artifact | 2026-10-25 | 2026-10-25 | auth-rate-limit-and-lockout.md, password-reset-account-hiding.md, configuration.md |
| S036 | docs/adr/0011-share-auth-rate-limit-counters-in-solid-cache.md | file | 2026-10-25 | 2026-10-25 | auth-rate-limit-and-lockout.md, configuration.md |
| S037 | docs/adr/0012-account-lockout-is-time-based-and-invisible.md | file | 2026-10-25 | 2026-10-25 | auth-rate-limit-and-lockout.md |
| S038 | specs/021-e2e-playwright-tests/research.md | feature-artifact | 2026-10-25 | 2026-10-25 | e2e-testing.md, e2e-scenario-design.md, development-setup.md, tech-stack.md, auth-rate-limit-and-lockout.md |
| S039 | docs/adr/0013-e2e-tests-with-playwright-and-dedicated-rails-env.md | file | 2026-10-25 | 2026-10-25 | e2e-testing.md, e2e-scenario-design.md |
| S040 | specs/023-board-member-search/research.md | feature-artifact | 2026-10-30 | 2026-10-30 | board-member-search.md, controller-groups.md, javascript-asset-pipeline.md, auth-rate-limit-and-lockout.md |
| S041 | docs/adr/0014-show-user-email-in-board-member-search.md | file | 2026-10-30 | 2026-10-30 | board-member-search.md |
| S042 | specs/025-my-past-posts/research.md | feature-artifact | 2026-11-11 | 2026-11-11 | my-posts-listing.md, controller-groups.md, domain-model.md, other-boards-listing.md, views-and-frontend.md |
| S043 | specs/025-my-past-posts/plan.md (summary) | feature-artifact | 2026-11-11 | 2026-11-11 | my-posts-listing.md |
| S044 | specs/026-article-search/research.md | feature-artifact | 2026-11-13 | 2026-11-13 | article-search.md, my-posts-listing.md, controller-groups.md |
| S045 | docs/adr/0015-article-search-with-like-and-ruby-side-readability.md | file | 2026-11-13 | 2026-11-13 | article-search.md |
| S046 | specs/027-my-page-settings-tab-first/research.md | feature-artifact | 2026-11-13 | 2026-11-13 | my-posts-listing.md |
| S047 | docs/adr/0016-public-author-page-and-shared-readability.md | file | 2026-12-25 | 2026-12-25 | author-page.md, article-search.md, controller-groups.md |
| S048 | specs/031-author-articles-page/research.md | feature-artifact | 2026-12-25 | 2026-12-25 | author-page.md, article-search.md, controller-groups.md, controllers-and-routing.md |
| S049 | specs/031-author-articles-page/plan.md (decision sections) | feature-artifact | 2026-12-25 | 2026-12-25 | author-page.md, controller-groups.md |
| S050 | app/javascript/controllers/index.js | file | 2026-12-25 | 2026-12-25 | stimulus-controllers.md, javascript-asset-pipeline.md |
| S051 | app/javascript/controllers/editor_controller.js | file | 2026-12-25 | 2026-12-25 | javascript-asset-pipeline.md, easymde-editor-migration.md, views-and-frontend.md, stimulus-controllers.md |
| S052 | docs/e2e-scenarios.md | file | 2026-12-25 | 2026-12-25 | e2e-scenario-design.md, e2e-testing.md |
| S053 | docs/adr/0017-require-current-password-only-to-change-password.md | file | 2026-12-25 | 2026-12-25 | theme-switch.md |

Note: domain-model.md exceeded the 600-word split threshold after S015's
update; its Authorization section was split into authorization.md (S002,
S004, S009, S012, S013 — no new source). Links in
image-upload-toolbar-button.md, javascript-asset-pipeline.md,
controllers-and-routing.md, and board-delete-id-confirmation.md were
retargeted to the new page accordingly.

Note: dark-theme-full-coverage.md exceeded the 600-word split threshold on
creation from S017; its Devise ERB→HAML/`.panel`→`.card` section (which also
carries an implementation-flag conflict) was split into
devise-views-format-conversion.md (S017 — no new source).

Note: controllers-and-routing.md exceeded the 600-word split threshold; its
"Controller groups" table was split into controller-groups.md (S004, S015,
S019, S023, S026, S028 — no new source).

Note: javascript-asset-pipeline.md would have exceeded the 600-word split
threshold with S050; its "Stimulus controllers" section was split into
stimulus-controllers.md, and links in board-delete-id-confirmation.md,
theme-switch.md and easymde-editor-migration.md were retargeted.
