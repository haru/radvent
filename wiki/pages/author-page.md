---
title: Public Author Page
type: decision
sources: [S047, S048, S049]
updated: 2026-12-25
---

# Public Author Page

`/users/:id` (`UsersController#show`, issue #372) lists the articles written on
that account's slots. The article header links the author name to it while the
account still exists; otherwise the name is plain text (S047).

## Routing

`GET /users/:id` and `GET /users/:id/page` are declared after `devise_for` and
accept digits only. `resources :users` sits before `devise_for`, so adding
`:show` there would capture `/users/sign_in` and `/users/edit` (S048).
**Rejected**: constrained `resources :users`; `/authors/:id` (S048).

## Access and accepted exposure

The page and its "load more" fragment are open to guests. An existing user with
nothing readable gets 200 with the name and an empty state, the same whether
there are no articles or only hidden ones; a missing user gets 404. Guests can
therefore collect every registered account name by walking the ids. This is
accepted, with no rate limit; hiding names needs a new ADR (S047).

`find_user` is shared, so admin `edit_info` / `update_info` / `destroy` on a
missing id also render the 404 page (S048).

**Rejected**: answering 404 when nothing is readable (S047).

## Selection and paging

`Item.authored_readable(author, viewer)` picks items by the slot's `user_id`,
never by display name. It shares the private readability and ordering method
with [Article Search](./article-search.md), so both follow the same rules
(S047). Ordering is publish date, then item id, both descending (S048).
**Rejected**: reusing `AdventCalendarItem.posts_of`, which filters by the
owner's own visibility, includes unpublished slots and orders by event start
date; rewriting visibility in SQL (S048).

Pages hold 20 items, loaded through Turbo Frame "load more"; the
`ItemIdPaging` concern is shared with search and page numbers are validated by
`LoadMorePage`. **Rejected**: a separate page size; a paging gem such as
kaminari (S048).

## Deliberately not added

No `Cache-Control: no-store` (the page relies on the Rails default, as article
pages do), no index on `advent_calendar_items.user_id` (no benefit at this
scale), and no schema change (S048, S049). The view separates a name `header`
from the list `section` so a profile can be added later, without an empty
placeholder (S048).

See [Controller Groups](./controller-groups.md) and
[Controllers and Routing](./controllers-and-routing.md).
