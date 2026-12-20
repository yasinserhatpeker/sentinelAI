# Data model: Two-step verification

Migration required: yes. Its files are generated inside the local api container (the `local_migrations` volume), never in the source tree, and never committed or pushed.

## TwoStepDevice

The second factor of one person.

| Field | Type | Rules |
|---|---|---|
| `user` | one-to-one → User, `on_delete=CASCADE` | one device per user |
| `secret_encrypted` | text | MultiFernet token of the 20-byte key; never returned after setup |
| `confirmed_at` | datetime, null | null while setup is pending; set by the first correct code |
| `last_used_step` | bigint, null | the last accepted 30-second step; a code must be for a later step |
| `created_at` | datetime | |

States:
- **pending** (`confirmed_at` null): created by setup. A new setup replaces it. It does not affect sign-in.
- **confirmed**: sign-in asks for the code.
- Turning it off or `reset_two_step` deletes the device and its recovery codes.

## RecoveryCode

| Field | Type | Rules |
|---|---|---|
| `device` | FK → TwoStepDevice, `on_delete=CASCADE` | 10 per device |
| `code_hash` | char(64) | SHA-256 hex of the normalised code; unique per device |
| `used_at` | datetime, null | set when used; a used code is refused |

Renewing deletes the old rows and creates 10 new ones.

## Workspace (changed)

| Field | Type | Rules |
|---|---|---|
| `require_two_step` | boolean, default false | set by the owner; checked by `two_step_blocks()` |

## Cache entries (not stored in the database)

| Key | Lifetime | Content |
|---|---|---|
| `two-step-challenge:<challenge>` | 5 min | user ID, hashed client address, first-step method, target, attempts |

## Session claims (tokens)

| Claim | Values |
|---|---|
| `amr` | `["pwd"]`, `["pwd","otp"]`, `["google","otp"]`, `["github","otp"]`, `["sso"]`, … |
| `auth_time` | Unix seconds of the sign-in, kept on refresh |

## Audit actions

`account.two_step_enabled`, `account.two_step_disabled`, `account.two_step_failed`,
`account.recovery_code_used`, `account.recovery_codes_renewed`, `account.two_step_reset`,
`workspace.two_step_required_changed`. Summary keys are limited to `method`, `remaining` and
`required`.
