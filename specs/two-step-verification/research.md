# Research: Two-step verification with an authenticator app

Decisions behind [plan.md](./plan.md). Each has a decision, why it was chosen, and the alternatives considered.

## R1. Code algorithm

- **Decision:** TOTP per RFC 6238, using HMAC-SHA1, 6 digits and a 30-second step. It is computed with Python's `hmac` in `auth/two_step.py`, and the tests use the RFC 6238 appendix vectors truncated to 6 digits. One step either side of the current one is accepted.
- **Why:** This is what every common authenticator app expects by default. The algorithm is short enough to own, and the published vectors prove it.
- **Alternatives:** `pyotp`, rejected to avoid a dependency for about 20 lines. SHA-256 or 8 digits, rejected because some apps ignore those parameters.

## R2. Replay protection

- **Decision:** Store the last accepted time step, `last_used_step`, and accept only a later step. The update is done in `select_for_update`.
- **Why:** This stops the same code from working twice, including two parallel requests.
- **Alternatives:** A cache of used codes, rejected because it is lost on a cache flush.

## R3. Key storage

- **Decision:** A 20-byte random key, encrypted with `MultiFernet` from `SENTINEL_TWO_STEP_KEY`. The setting is comma-separated for rotation, newest key first, the same as `SENTINEL_SSO_KEY`.
- **Why:** It follows the project's existing secret pattern. Losing the database alone does not reveal any key.
- **Alternatives:** Reusing `SENTINEL_SSO_KEY`, rejected so that one key's compromise or rotation does not affect the other. A key derived from `DJANGO_SECRET_KEY`, rejected because rotating that key would break every device.

## R4. Recovery codes

- **Decision:** 10 codes of 10 base32 characters, shown as `XXXXX-XXXXX`. Each code is stored as SHA-256 and compared after normalising case and dashes. Using one is audited along with the remaining count.
- **Why:** Each code has 50 bits of entropy and only one attempt per challenge, so a plain hash is enough. A slow hash would only slow down sign-in.
- **Alternatives:** bcrypt per code, rejected because a check would have to try all 10 slow hashes.

## R5. The step between first sign-in and session

- **Decision:** A random 32-byte challenge, URL-safe, kept in the cache for 5 minutes. It holds the user ID, the client address (hashed, as the existing limits do), the first-step method, the post-sign-in target (`next` or invitation) and an attempt count. After 5 failures it is deleted.
  - For a password sign-in, the challenge comes back in the JSON answer.
  - For Google or GitHub, the callback redirects to `/login#two-step=<challenge>`. The fragment stays in the browser and never reaches server logs.
- **Why:** It is short-lived and limited, it is not tied to a session cookie, and it works for both the JSON and the redirect sign-in flows.
- **Alternatives:** A signed JWT challenge, rejected because it cannot count attempts or be revoked. A query parameter, rejected because it would reach access logs.

## R6. Session claims

- **Decision:** Tokens carry `amr`, a list such as `["pwd","otp"]`, `["google","otp"]`, `["github","otp"]` or `["sso"]`, and `auth_time`. `RefreshView` copies both claims onto the next token. Tokens without `amr` count as having no second step.
- **Why:** The project rule and the re-sign-in rule both need these facts on every request, without a database read.
- **Alternatives:** A database session table, rejected because the project uses stateless access tokens.

## R7. QR code

- **Decision:** `segno` renders the `otpauth://totp/SentinelAI:<username>?secret=…&issuer=SentinelAI&period=30&digits=6` link as an inline SVG string in the setup answer. The key is also shown in groups of four characters for typing it in.
- **Why:** It is pure Python under the BSD licence with no system libraries. The key never passes through a browser package or a third-party service.
- **Alternatives:** A frontend QR package, rejected because it adds a dependency and needs the raw link in page code anyway. A QR image service, rejected because it would send the key to a third party.

## R8. Passwordless accounts

- **Decision:** Accounts that sign in only with Google or GitHub can turn two-step verification on. Turning it off or renewing codes needs a current code and `auth_time` within the last 5 minutes. Otherwise the answer is `403 reauthentication_required`, and the dashboard sends the person through their provider sign-in, which includes the code step, and back.
- **Why:** It matches the answer "fresh Google or GitHub sign-in" in the spec without a second kind of provider flow.
- **Alternatives:** Recovery code plus current code, rejected because it uses up a recovery code for a routine action.

## R9. Project rule check

- **Decision:** `two_step_blocks(request, workspace)` lives next to `sso_blocks()`. It blocks when `workspace.require_two_step` is set, the user is not the superuser, the session is not company sign-in, and `"otp"` is not in `amr`. The answer is `403 two_step_setup_required`, a distinct code so the dashboard can route to setup.
- **Why:** It reuses the existing per-request project resolution. Account endpoints are not project-scoped, so setup stays reachable.
- **Alternatives:** Checking at sign-in only, rejected because a project's rule can change during a session.
