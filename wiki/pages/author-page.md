---
title: Public Author Page
type: decision
sources: [S047]
updated: 2026-12-25
---

# Public Author Page

`/users/:id` (`UsersController#show`, issue #372) lists the articles written on
that account's slots. The article header links the author name to it while the
account still exists; otherwise the name is plain text (S047).

## Access and accepted exposure

The page and its "load more" fragment are open to guests. Only digits match the
route, declared after `devise_for` so devise paths are never captured. An
existing user with nothing readable gets 200 with the name and an empty state,
the same whether there are no articles or only hidden ones; a missing user gets
404. Guests can therefore collect every registered account name by walking the
ids. This is accepted, with no rate limit; hiding names needs a new ADR (S047).

## Selection

`Item.authored_readable(author, viewer)` picks items by the slot's `user_id`,
never by display name. It shares the private readability and ordering method
with [Article Search](./article-search.md), so both follow the same rules
(S047).

Rejected: answering 404 when nothing is readable (S047).

See [Controller Groups](./controller-groups.md).
