# API contract: Two-step verification

Every endpoint is under the existing CSRF and same-site rules for `/api/auth/`. Bodies and answers are JSON. No secret, code or link appears in a path or query.

## Changed

### `POST /api/auth/v1/login/`

| Case | Answer |
|---|---|
| No device, correct password | as today: `200 {access, user}` with the refresh cookie |
| Confirmed device, correct password | `200 {"two_step_required": true, "challenge": "<43 chars>"}`, no cookie |
| Wrong password or locked out | as today: `401 invalid_credentials` |

### `GET /api/auth/v1/social/<provider>/callback/`

With a confirmed device, the callback redirects to `/login#two-step=<challenge>` instead of starting a session. The challenge carries the original target.

### `POST /api/auth/v1/refresh/`

As today, plus the new token copies `amr` and `auth_time`.

## New

| Method and path | Body | Success | Errors |
|---|---|---|---|
| `POST /api/auth/v1/two-step/verify/` | `{challenge, code}` (code is 6 digits or a recovery code) | `200 {access, user, recovery_codes_left?}` + refresh cookie, `amr` includes `otp`; `next` returned when the challenge had one | `401 two_step_invalid`, `401 two_step_expired` |
| `GET /api/auth/v1/two-step/` | none | `200 {enabled, confirmed_at, recovery_codes_left, has_password, available}` | `401` |
| `POST /api/auth/v1/two-step/setup/` | none | `200 {otpauth_url, qr_svg, secret_groups}` | `409 two_step_already_enabled`, `400 two_step_not_for_sso`, `503 two_step_unavailable` |
| `POST /api/auth/v1/two-step/confirm/` | `{code}` | `200 {recovery_codes: [10]}`; the session is re-issued with `otp` in `amr` | `400 two_step_invalid`, `404 two_step_not_started` |
| `POST /api/auth/v1/two-step/disable/` | `{code, password?}` | `204` | `400 two_step_invalid`, `403 reauthentication_required` |
| `POST /api/auth/v1/two-step/recovery-codes/` | `{code, password?}` | `200 {recovery_codes: [10]}` | `400 two_step_invalid`, `403 reauthentication_required` |
| `PUT /api/workspaces/v1/security/` | `{require_two_step}` | `200 {require_two_step}` (owner only) | `403`, `404` |

`password` is required when the account has a usable password. Without one, the session's `auth_time` must be within the last 5 minutes.

## Project-scoped requests

For a project with `require_two_step`, any project-scoped request from a session without `otp` in `amr` answers `403 {"detail": "two_step_setup_required"}`. These are exempt: the superuser, company sign-in sessions and the account endpoints above.

## Management command

`python manage.py reset_two_step <username> --reason "<text>"`: deletes the device and its recovery codes and audits `account.two_step_reset` with the actor `system` and the reason's length (not its text). It exits with an error for an unknown user or a user without a device.
