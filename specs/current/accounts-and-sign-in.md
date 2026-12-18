# Accounts and sign-in — how it works today

Last checked against the code: 2026-12-18.

## Ways to sign in

| Way | Who can use it | Session |
|---|---|---|
| Email or username with a password | Any account that has a password | Up to 1 day, renewed while in use |
| Google or GitHub | Anyone, when this installation has credentials for that provider | Same as a password |
| Company sign-in (OpenID Connect) | Members of an enterprise project that set it up | Ends 8 hours after sign-in |

Code: `backend/sentinel/views/auth.py`, `views/social.py`, `views/sso.py`, `auth/oidc.py`,
`auth/social.py`. Setup: [`social-sign-in.md`](../../docs/guides/social-sign-in.md) and
[`sso.md`](../../docs/guides/sso.md).

## Where sign-in works

- The API accepts sign-in, sign-up, refresh and sign-out only from the address in
  `SENTINEL_PUBLIC_URL`. While that is a local address, `localhost:5174` and `127.0.0.1:5174` work
  too. Any other address, and every cross-site request, gets 403.
- The host name of that address is accepted as well. An empty or malformed value stops startup.
- Code: `backend/config/origins.py`.

## Which address is counted

- The limits below count the visitor's address. Behind proxies listed in
  `SENTINEL_TRUSTED_PROXIES`, it comes from `X-Forwarded-For`, read from the right. Without the
  setting it is the address that connected, so visitors behind a proxy share one count.
- An IPv6 visitor counts per `/64` network. Addresses are hashed in the cache and never stored.
- Code: `backend/config/proxies.py`, `backend/sentinel/common/client_address.py`.

## Signing up

- With a password, a person gives name, email, password and project name. With Google or GitHub,
  name and email come from the provider and the project gets the person's name.
- Both create an account and a free project the person owns. The username is the email in small
  letters.
- A password has at least 8 characters with a capital letter and a special character, in any
  alphabet. Common passwords and ones close to the name or email are refused. The rule applies
  when a password is set; older passwords still work.
- The page can generate a strong password and rates the typed one. Both happen in the browser.
- One network address can create 5 accounts an hour.
- Password sign-up does not verify the email address. Google and GitHub emails must be verified by
  the provider.

## Matching a provider account to a person

- Google, GitHub and company accounts are recognised by the provider's permanent ID, never by
  email.
- If the email already belongs to an account, the sign-in is refused and nothing is connected. The
  person signs in the usual way and then connects: Google and GitHub on the Profile page, a
  company account in Settings.
- A person can connect one Google and one GitHub account. The last way to sign in cannot be
  disconnected.

## Sessions

- The access token lives 10 minutes and only in the page's memory.
- The refresh token is an HttpOnly cookie for `/api/auth/`. It is replaced at each use, and the old
  one stops working. Signing out ends it.
- Every sign-in cookie is marked `Secure` when `SENTINEL_PUBLIC_URL` starts with `https`, and not on
  a local `http` address. A public `http` address stops startup. Code: `backend/config/origins.py`.
- Company sessions are not extended past 8 hours and stop when the project removes its provider.
- Five failed passwords for one address and identifier block that pair for 15 minutes. The answer
  is the same as for a wrong password. Google, GitHub and company sign-in share a limit of 30
  requests a minute per address.

## Projects and invitations

- A project can require company sign-in. Every other session then gets "not found" for it, except
  the owner who turned the rule on and the superuser.
- Company sign-in creates the membership, with a role from the provider's groups or the project's
  default. An owner's role is never changed by a group.
- An invitation link works once, for 7 days. It survives signing in or up, including a cancelled
  Google or GitHub sign-in.

## What is kept and logged

- Provider accounts: provider, permanent ID, email and times. No provider token is stored.
- Sign-ups, sign-ins, refusals, connecting and disconnecting are written to the audit trail. Failed
  attempts hold a keyed hash of the identifier, not the identifier.
- One-time codes in callback addresses are removed from server logs and telemetry.
- Every field is listed in [`data-inventory.md`](../../docs/security/data-inventory.md).

## Known limits

- There is no password reset and no email verification.
- There is no two-step verification; it is planned in `enterprise-readiness`.
- One installation has one public address.

## Specs

`saas-workspaces-signup`, `oidc-single-sign-on`, `workspace-roles-and-audit`,
`signup-password-rule`, `social-sign-in`, `configurable-sign-in-origins`
