# Quickstart: check two-step verification end to end

## Prerequisites

- The local stack is running with `SENTINEL_TWO_STEP_KEY` set in `.env` (generate it with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`).
- The model migration has been generated and applied inside the api container (`docker compose exec api python manage.py makemigrations sentinel && docker compose exec api python manage.py migrate`); the files stay in the `local_migrations` volume.
- An authenticator app is on a phone, and two test accounts exist: one with a password and one Google or GitHub only.

## Scenarios

1. **Turn on:** Profil → Hesap güvenliği → turn on. Scan the QR code, enter the code and save the 10 recovery codes. Expect "on", with 10 codes left.
2. **Sign in with a code:** sign out, then sign in with the password. Expect the code step and no dashboard; after the code, the dashboard.
3. **Recovery code:** sign in again and use one recovery code. Expect 9 left; the same code fails next time.
4. **Limits:** enter 5 wrong codes and expect to be sent back to the password step. Wait 5 minutes on the code step and expect the same.
5. **Google or GitHub:** turn it on for the passwordless account, then sign in with the provider. Expect the code step after the provider returns.
6. **Project rule:** as owner, Ayarlar → require two-step verification. Sign in as a member without it and expect the setup screen before the project. A company sign-in member goes straight in.
7. **Turn off and renew:** with password and code, renew and then turn off. For the passwordless account, try after 5 minutes and expect to be asked to sign in again.
8. **Reset:** `docker compose exec api python manage.py reset_two_step <username> --reason "lost phone"` turns it off, and the audit trail shows `account.two_step_reset`.
9. **Nothing leaks:** `docker compose logs api | grep -Ei "otpauth|secret="` finds nothing, and the audit entries hold only `method`, `remaining` and `required`.

Automatic checks: `docker compose exec api python manage.py test sentinel.tests.auth.test_two_step`, then `cd frontend && npx vitest run && npx vue-tsc --noEmit`. The contracts are in [contracts/api.md](./contracts/api.md) and the data in [data-model.md](./data-model.md).
