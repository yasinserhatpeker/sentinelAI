# Sign in with Google and GitHub

Spec `social-sign-in`. People can sign in, sign up and connect a Google or GitHub account once
this installation has its own app at the provider. Each provider is optional: one without
credentials shows no button.

`<address>` below is `SENTINEL_PUBLIC_URL`, the address people open the dashboard at. The
callback must match it exactly, including `http` or `https`, the port and the final `/`.
Providers accept `http` only for `localhost`, and the API refuses a public `http` address at
startup. Sign-in is refused from any other address.

Replace `<address>` before pasting. For example, with `SENTINEL_PUBLIC_URL=http://localhost:5174`:

```text
http://localhost:5174/api/auth/v1/social/google/callback/
http://localhost:5174/api/auth/v1/social/github/callback/
```

## Google

1. In the [Google Cloud console](https://console.cloud.google.com/auth/overview), create a
   project for SentinelAI and fill in the app name and contact email under **Branding**. Google
   shows this name on its sign-in page, so a client from another project shows that app's name.
2. Under **Audience**, choose **External**. While the app is in testing, only the people you add
   as test users can sign in.
3. Under **Clients**, create a client of type **Web application** and add this authorized
   redirect URI: `<address>/api/auth/v1/social/google/callback/`
   Leave **Authorized JavaScript origins** empty.
4. Put the client ID and secret in `.env` as `SENTINEL_GOOGLE_CLIENT_ID` and
   `SENTINEL_GOOGLE_CLIENT_SECRET`.

## GitHub

1. In GitHub, open **Settings → Developer settings → OAuth Apps** and create an app.
2. Set the homepage to `<address>` and the callback URL to
   `<address>/api/auth/v1/social/github/callback/`. Leave wildcard matching off.
3. Generate a client secret. Put both values in `.env` as `SENTINEL_GITHUB_CLIENT_ID` and
   `SENTINEL_GITHUB_CLIENT_SECRET`.

Recreate the `api` service after changing `.env`. Secrets belong only there.

## How accounts are matched

- A person is recognised by the provider's permanent account ID, not by email.
- A new person gets an account without a password and a free project.
- If the email already belongs to an account, nothing is connected. The person signs in the
  usual way and connects the provider on the Profile page. Sign-up does not verify emails, so
  connecting by email alone could give someone else access to the account.
- A project that requires company sign-in stays closed to these sessions.
- The last way to sign in cannot be disconnected.

There is no password reset. If someone else registered a person's email first, an administrator
has to resolve it.
