# SentinelAI

SentinelAI is an AI Site Reliability Engineering (AI SRE) application. It works with any
software system, from a single application to a large microservice setup. It watches
your services, notices when something goes wrong, groups the signs into one incident,
points to the most likely cause and tells your team.

- **Watch.** Services send HTTP, database, runtime and queue telemetry, release events
  and technical evidence, over OpenTelemetry or SentinelAI's own API.
- **Detect.** Every five minutes, statistical baselines and a per-service Isolation
  Forest (scikit-learn) check each service against its own normal.
- **Correlate.** Related anomalies across services become one incident with a timeline,
  evidence and nearby releases.
- **Explain.** Every incident gets a built-in finding on where the problem started. An
  external LLM API can add a root cause suggestion when an installation turns it on. Both
  are advisory and never trigger an action on their own.
- **Notify.** The dashboard inbox, Slack and Microsoft Teams hear when an incident opens,
  gets worse or is resolved.

The repository contains only SentinelAI and runs locally in Docker. It names, contains and
builds no monitored system: every system, the demo shop included, connects from outside with
a project key. The demo shop has its own repository, [sentinel-demo-shop](https://github.com/yasinserhatpeker/sentinel-demo-shop)
(private).

> **Scope:** this repository is for local development and demonstration. It contains no
> production deployment. Fault injection only targets services that the demo project declares.

## Contents

- [Features](#features)
- [Architecture](#architecture)
- [Technology](#technology)
- [Getting started](#getting-started)
- [Dashboard](#dashboard)
- [Projects, plans and ingestion keys](#projects-plans-and-ingestion-keys)
- [Telemetry and detection pipeline](#telemetry-and-detection-pipeline)
- [Incidents and root cause suggestions](#incidents-and-root-cause-suggestions)
- [Management commands](#management-commands)
- [Development](#development)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [Continuous integration](#continuous-integration)
- [Documentation](#documentation)

## Features

- **OpenTelemetry ingestion.** Traces and metrics arrive over OTLP, either directly from
  a service SDK or through an OpenTelemetry Collector. Payloads are validated for shape,
  timestamps and size, and malformed data is rejected.
- **Multi-project accounts.** Self-service signup, one or more projects per account,
  per-project ingestion keys and a guided setup page that confirms when the first
  service connects.
- **Anomaly detection.** Static thresholds, a Median-MAD baseline and a per-service
  Isolation Forest score every five-minute window. A newly trained model stays inactive
  until a person activates it.
- **Incident correlation.** Related anomalies across services become one incident with
  a timeline, scoped metrics, technical evidence and nearby releases.
- **Root cause analysis.** A built-in finding names the service that changed first and
  the checks to run, with no external call. Optionally, a bounded, redacted incident
  context is sent to OpenAI or Gemini. The answer cites evidence IDs, lists alternative
  hypotheses and next steps, and is written in the reader's language.
- **Notifications.** A per-member inbox in the dashboard, plus Slack and Microsoft Teams
  channels per project. See [docs/guides/notifications.md](docs/guides/notifications.md).
- **Sign-in and roles.** Password, Google or GitHub sign-in, and company sign-in (SSO over
  OpenID Connect) on the Enterprise plan. Project members have roles, and changes are
  recorded in an audit log. See [social sign-in](docs/guides/social-sign-in.md) and
  [SSO](docs/guides/sso.md).
- **Release events.** `deployment.v1` records when a service version went live, so
  incidents can show releases that happened just before them.
- **Fault lab.** Eight fault types can be injected into a connected demo system under real
  traffic to measure detection quality against ground truth.
- **Bilingual dashboard.** Turkish (default) and English, with light and dark themes.

## Architecture

```text
                 Vue 3 dashboard (localhost:5174)
                              │
              Django REST API + JWT (localhost:8000)
                 │                          │
            PostgreSQL              Redis + Celery worker + Celery Beat
   raw event → minute aggregate → features.v2 → detection → incident → suggestion
                 ▲
     OTLP over HTTP, with a project key (snt_…)
                 │
- - - - - - - - -│- - - - - - - - - - - - - - - - - - - - outside this repository
   a monitored system: its services, directly or through its own Collector
```

A monitored system sends telemetry to the authenticated `/api/otlp/` endpoints. The key
decides which project the data belongs to. Celery Beat builds minute aggregates every minute.
Every five minutes it builds feature windows, scores them and deletes raw events that
have passed the retention period.

### Repository layout

| Path | Contents |
|---|---|
| `backend/` | Django project (`config/`) and the `sentinel` application |
| `backend/sentinel/` (root) | Django and Celery entry points: `apps.py`, `urls.py`, `tasks.py` |
| `backend/sentinel/views/` | API endpoints by area: `auth`, `ingestion`, `telemetry`, `overview`, `incidents`, `detection`, `faults`, `workspaces`, `health` |
| `backend/sentinel/serializers/` | Request validation and response shapes, one module per API area (same names as `views/`) |
| `backend/sentinel/models/` | Data models: `telemetry`, `detection`, `incidents`, `experiments`, `workspaces` |
| `backend/sentinel/auth/` | Dashboard roles, login backend, ingestion keys for monitored systems and the Collector |
| `backend/sentinel/workspaces/` | Tenant scope, request workspace resolution, service registry |
| `backend/sentinel/ingestion/` | OTLP decoding into the `telemetry.v1` contract |
| `backend/sentinel/telemetry_pipeline/` | Raw event storage, minute aggregates, feature windows, data quality, recovery |
| `backend/sentinel/detection/` | Baseline detectors, Isolation Forest, evaluation and model readiness |
| `backend/sentinel/detection/benchmarks/` | Offline external benchmarks (RCAEval, PetShop) and their stored results |
| `backend/sentinel/incidents/` | Incident correlation and root cause analysis |
| `backend/sentinel/faults/` | Fault experiments and ground truth |
| `backend/sentinel/common/` | API exception handler, security headers, the backend's own OpenTelemetry setup |
| `backend/sentinel/management/commands/` | Experiment, evaluation and administration commands (grouped in its `README.md`) |
| `backend/sentinel/tests/` | Tests, one sub-package per area above |
| `frontend/src/views/` | Pages: landing, sign in, sign up, contact and the dashboard screens |
| `frontend/src/components/` | `public/` (landing and contact), `dashboard/`, `shared/` |
| `frontend/src/stores/`, `telemetry/`, `incidents/` | Pinia stores, API clients and screen logic |
| `frontend/src/api/` | Session (sign-in, CSRF, token refresh), the shared request helper, and the active workspace and environment sent with every request |
| `frontend/src/experiments/` | Fault experiments: API client, types, presets, steps, labels and demo activity |
| `frontend/src/onboarding/` | Home greeting, home copy and the guided tour |
| `frontend/tests/` | Vitest tests, in the same folders as the `src/` code they cover |
| `frontend/src/i18n/` | Turkish and English copy and the language switch |
| `telemetry/` | OpenTelemetry Collector configuration |
| `docs/` | Guides and dated reports, starting at [docs/README.md](docs/README.md) |
| `specs/` | Requirements, design decisions and task lists, with finished work in `specs/archive/` |

## Technology

| Layer | Stack |
|---|---|
| API | Python 3.13, Django 5.2, Django REST Framework, Simple JWT |
| Background work | Celery 5.5 with Redis, Celery Beat |
| Storage | PostgreSQL |
| Telemetry | OpenTelemetry SDK and Collector, OTLP over HTTP and gRPC |
| Detection | scikit-learn (Isolation Forest), statistical baselines |
| Root cause suggestions | External LLM API: OpenAI Responses API or Google Gemini |
| Dashboard | Vue 3, TypeScript, Pinia, Vue Router, Tailwind CSS 4, Vite |
| Tests | Django test runner, unittest, Vitest, vue-tsc |
| Runtime | Docker Compose, GitHub Actions for CI |

## Getting started

### Requirements

- Git
- Docker Desktop, or Docker Engine with the Compose plugin
- At least 6 GB of free memory for Docker
- Free ports `5174`, `8000`, `4317` and `4318`

Python, Node.js, PostgreSQL and Redis do not need to be installed on the host.

### 1. Clone the repository

```bash
git clone https://github.com/yasinserhatpeker/sentinel-AI.git
cd sentinel-AI
```

### 2. Create the local environment file

```bash
cp .env.example .env
```

Replace every placeholder in `.env`. These values are for your machine only and are
never committed. To generate a random value:

```bash
openssl rand -hex 32
```

| Variable | Required | Purpose |
|---|---|---|
| `DJANGO_SECRET_KEY`, `JWT_SIGNING_KEY` | Yes | Django and token signing |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Yes | Main database |
| `SENTINEL_OTLP_INGEST_KEY` | No | Key of the bundled Collector, whose data goes to the demo project. Systems that connect with a project key do not need it |
| `SENTINEL_FAULT_CONTROL_SECRET` | For fault experiments | Signs fault requests to the demo system, which must hold the same value |
| `RAW_TELEMETRY_RETENTION_DAYS` | No | Raw event retention, 3 days by default |
| `INCIDENT_LLM_ENABLED`, `INCIDENT_LLM_PROVIDER`, `INCIDENT_LLM_MODEL`, `INCIDENT_LLM_API_KEY`, `GEMINI_API_KEY` | No | Optional external suggestions, off by default. See [Incidents and root cause suggestions](#incidents-and-root-cause-suggestions) |
| `VITE_CONTACT_EMAIL` | No | Address shown on the contact page |
| `SENTINEL_DEBUG` | No | `true` shows Django's debug pages; off by default and allowed only on a local address. See [Debug pages](docs/guides/local-dashboard.md#debug-pages) |
| `SENTINEL_TRUSTED_PROXIES` | Behind a proxy | Lets sign-up and sign-in limits count each visitor. See [the dashboard guide](docs/guides/local-dashboard.md#sign-in-limits-behind-a-proxy) |

### 3. Start the stack

```bash
docker compose up -d --build
docker compose ps
```

The first build takes a few minutes. On start, the API generates and applies migrations
inside its own volume. Migration files are not kept in the repository.

### 4. Create an account

Open [http://localhost:5174](http://localhost:5174) and sign up, or create a developer
account from the command line:

```bash
docker compose exec api python manage.py createsuperuser
```

Sign in with a username or email. For end users who should only watch the system, create
an [operator account](docs/guides/operator-access.md) instead of a superuser. Operators
see the monitoring and incident screens but not developer actions such as the fault lab.

### 5. Connect a system

SentinelAI starts empty and shows data once a system reports to it.

- **Your own system:** create a project key on the Setup page and add the lines it shows to
  your services. See [docs/guides/connect-services.md](docs/guides/connect-services.md).
- **The demo shop:** five small services with a traffic generator and fault hooks, in
  [sentinel-demo-shop](https://github.com/yasinserhatpeker/sentinel-demo-shop). Its README has the steps;
  the SentinelAI side is in [docs/guides/demo-system.md](docs/guides/demo-system.md).

## Dashboard

| Screen | What it shows |
|---|---|
| Home | A short summary of the system and Sentinel's latest findings |
| Overview | Health of every service, the slowest `p95` latency and active faults |
| Services | HTTP, runtime, database and queue metrics of the selected service |
| Incidents | Related anomalies, technical evidence, nearby releases and the root cause suggestion |
| Experiments | Controlled fault experiments. Shown in the demo project and run by developers only |
| Setup | Ingestion keys, connection snippets and a live connection check |

The top bar holds the project switcher, the language menu and the theme toggle. When a
metric has not been observed yet, the dashboard shows it as missing instead of inventing
a zero.

## Projects, plans and ingestion keys

Every account owns one or more projects (workspaces). Telemetry, incidents and services
always belong to exactly one project, and every query is scoped by project, service and
environment.

| Plan | Projects per account |
|---|---|
| Free | 1 |
| Premium | 5 |
| Enterprise | No fixed limit |

Plans do not limit the number of services. A plan is changed by an administrator with
`set_account_plan` or `set_workspace_plan`.

Each project issues its own ingestion keys (`snt_…`). A key is shown once, can be revoked
at any time and decides which project the data belongs to. The Setup page walks through
three ways to connect a service (directly from the SDK, through Docker Compose, or through
an existing Collector) and checks for the first incoming service. See
[docs/guides/connect-services.md](docs/guides/connect-services.md).

## Telemetry and detection pipeline

```text
Raw telemetry event (3 days by default, RAW_TELEMETRY_RETENTION_DAYS)
        ↓
1-minute aggregate
        ↓
5-minute features.v2 window (lags, rolling statistics, time and dependency context)
        ↓
Static threshold / Median-MAD / active Isolation Forest
        ↓
Detection decision → incident → optional root cause suggestion
```

Missing signals stay `NULL` instead of becoming zero. Every detection decision records
its input event IDs, model version and configuration. Training a new Isolation Forest
model and activating it are separate steps, and activation always needs a person.

Further reading:

- [Telemetry and OTLP](telemetry/README.md)
- [Feature pipeline](docs/telemetry/feature-pipeline.md)
- [Anomaly detection and controlled faults](docs/detection/anomaly-detection-and-faults.md)
- [External validation on RCAEval and PetShop](docs/detection/external-validation.md)

To rebuild feature windows from stored history, see
[Feature pipeline → Operations](docs/telemetry/feature-pipeline.md#operations).

## Incidents and root cause suggestions

Incidents move through `open → investigating → resolved`, and every status change records
who made it and when.

Every incident shows a built-in finding with no external call: the service whose own
measurements changed meaningfully first (then most), the change against its normal, one
check per changed signal, a recent release of that service if there is one, and the
services affected after it. The finding is computed from stored decisions each time the
incident is opened, cites the decision IDs it used and is the same for the same incident.

External LLM suggestions are optional and **off by default** (`INCIDENT_LLM_ENABLED=false`):
no incident context leaves the system and the dashboard offers no request action. When an
installation turns them on after a privacy review:

- A Celery task builds a bounded context with at most 20 technical records. Services,
  releases and evidence are replaced with temporary aliases. Timestamps, trace IDs,
  deployment IDs and incident IDs stay local.
- The provider must answer with a probable cause, a confidence level, the evidence IDs it
  relies on, alternative hypotheses and next steps. Unknown evidence IDs or malformed
  output are rejected.
- The suggestion is written in the dashboard language (Turkish or English).
- A failed call leaves the incident unchanged. Nothing is remediated automatically.

To turn external suggestions on, set the switch and one provider in `.env`, then recreate
the api and worker:

```bash
INCIDENT_LLM_ENABLED=true

# OpenAI (default provider)
INCIDENT_LLM_PROVIDER=openai
INCIDENT_LLM_API_KEY=<your key>
INCIDENT_LLM_MODEL=<model name>

# or Google Gemini
INCIDENT_LLM_PROVIDER=gemini
GEMINI_API_KEY=<your key>
```

```bash
docker compose up -d --force-recreate api worker
```

Details, including the `deployment.v1` release event contract, are in
[docs/incidents/correlation.md](docs/incidents/correlation.md).

## Management commands

Run each with `docker compose exec api python manage.py <command>`. The full list, grouped
by purpose (setup and local repair, fault experiments, model and detector reports,
external benchmarks, root-cause analysis accuracy), is in
[backend/sentinel/management/commands/README.md](backend/sentinel/management/commands/README.md).

The eight fault types are `high_latency`, `error_burst`, `database_slowdown`,
`queue_backlog`, `cpu_spike`, `database_load`, `memory_pressure` and `task_failure`.

## Development

Backend code is copied into the image, so rebuild after a backend change:

```bash
docker compose up -d --build api worker beat
```

The frontend runs with a bind mount and Vite reloads changes on its own.

Tests and checks:

```bash
docker compose run --rm --build --no-deps api python manage.py test sentinel --settings=config.test_settings
docker compose run --rm frontend npm test
docker compose run --rm frontend npm run build
docker compose config --quiet
```

`npm run build` type-checks with `vue-tsc --noEmit` before the Vite build.

Logs:

```bash
docker compose logs -f api worker beat
```

`docker compose down` stops the stack and keeps the data. `docker compose down -v`
permanently deletes every local database, account and all stored telemetry.

## Troubleshooting

| Symptom | What to check |
|---|---|
| The dashboard does not open | `docker compose ps` shows `api` and `frontend` running |
| Sign-in fails | Create the account with `createsuperuser` or check the [operator group](docs/guides/operator-access.md) |
| No telemetry appears | The connected system holds an active project key and has traffic, then `docker compose logs api` |
| The Collector uses old settings | `docker compose restart otel-collector` |
| Backend code looks outdated | `docker compose up -d --build api worker beat` |
| No root cause suggestion | The provider key is set and the worker was recreated after the change |
| An error page has no details | The traceback is in `docker compose logs api`; see [Debug pages](docs/guides/local-dashboard.md#debug-pages) |
| A port is already in use | Stop the conflicting process or change the host port in `docker-compose.yml` |

## Contributing

Read [CLAUDE.md](CLAUDE.md) before making a change. `AGENTS.md` points to it. Significant
work follows the spec workflow in [specs/README.md](specs/README.md):
`draft → active → done`, with finished specs moved to `specs/archive/`.

| Branch | Use |
|---|---|
| `feature/<topic>` | New functionality |
| `fix/<topic>` | Bug fixes |
| `chore/<topic>` | Tooling, CI and maintenance |

Branches are cut from `core-development` and merged back into it through a pull request.
`core-development` is merged into `main` for a release. Merged branches are deleted.
Commit subjects use `<type>: <short subject>` with a `Spec: <slug>` trailer.

## Continuous integration

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs three jobs in parallel on
every pull request to `core-development` or `main` and on every push to those branches:

| Job | What it runs |
|---|---|
| `backend` | Django tests (SQLite, `config.test_settings`) |
| `frontend` | `npm ci`, `npm test`, `npm run build` (vue-tsc and Vite) |
| `runtime-smoke` | Whitespace check on changed lines, Compose validation, full stack start with `.env.example`, API and dashboard responses, cleanup in every case |

All three jobs are required checks on both branches. CI uses only the sample values in
`.env.example` and needs no secrets or external services. Delivery (CD) will get its own
spec when the application goes live.

## Documentation

[docs/README.md](docs/README.md) indexes the guides, the telemetry and detection
references, and dated experiment reports in `docs/history/`. Some guides under `docs/`
are written in Turkish.
