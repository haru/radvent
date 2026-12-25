# 0017. Require the current password only to change the password

## Status

Accepted

## Context

Devise's default account update asks for the current password on every change,
so renaming an account forced users to type their password (spec 033).
ADR-0004 moved theme selection to a separate `PATCH /theme` endpoint because
Devise's form demanded the current password for every update, and it suggested
that future settings not needing the current password use a small dedicated
endpoint instead of extending the Devise form. That decision still stands for
theme selection and is not changed here.

Name and email, however, are profile fields of the account itself and already
live in the shared Devise edit form. A dedicated endpoint would duplicate that
form, its validations and its error rendering (DRY), so this ADR keeps them in
the shared form and makes the current password check conditional instead. This
is a deliberate departure from the ADR-0004 suggestion for these two fields.

## Decision

- `Users::RegistrationsController#update_resource` calls Devise's default
  (current password required) when the new password or its confirmation is
  present. Otherwise it calls `update_without_password` and ignores any
  submitted `current_password`.
- Blank means missing, empty or whitespace only. The decision is made on the
  server only.
- A confirmation-only input counts as a password change attempt, so it is
  checked against the current password and fails instead of being ignored.
- The form hint tells users the current password is needed only to change the
  password (ja and en).

## Consequences

- We accept that someone with a hijacked session can change the email address
  without the password, which can ease an account takeover through password
  reset. This was chosen explicitly for usability.
- Name and email changes keep their normal validations and error messages.
