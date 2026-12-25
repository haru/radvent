# 0016. Public author page and shared readability check

## Status

Accepted

## Context

Readers want to find other articles by the same author (spec 031, issue #372).
The article header links to `/users/:id`, a page listing the articles written
on that account's slots. It must never show an article the viewer cannot open.
Until now account names were not reachable by numeric id.

## Decision

- The author page (`/users/:id` and its "load more" fragment) is open to
  guests. Only digits match the route, and it is declared after `devise_for`
  so that the devise paths are never captured.
- An existing user with no article the viewer can read answers 200 with the
  account name and an empty-state message, the same whether there is no
  article at all or only hidden ones. A missing user answers 404.
- We accept that a guest can therefore collect the account name of every
  registered user, including users who never published anything, by opening
  `/users/1`, `/users/2` and so on. No rate limit is added.
- The article header links the author name only when the slot's account still
  exists. Deleting a user does not touch their slots (`user_id` stays as it is),
  so the name of a deleted user is shown as plain text.
- `Item.authored_readable` and `Item.search_readable` share one private
  method for the readability check and the ordering (the approach of ADR-0015).
  They also share the paging concern `ItemIdPaging`.
- Orphaned items (slot, event or board row missing) are broken data: they are
  not filtered out, so a query that reaches one fails with a 500. Deletes made
  through the app cascade, so normal use does not create them.

## Consequences

- Account names are public. A future change that wants to hide them needs a new
  ADR (for example answering 404 when nothing is readable).
- A new condition added to `Item#readable?` has to be mirrored in one place,
  `Item.readable_ids`; the specs of both queries check that they agree.
- As with search, a slot whose date does not exist in its month raises
  `Date::Error`, so such a row makes its author's page fail with a 500.
