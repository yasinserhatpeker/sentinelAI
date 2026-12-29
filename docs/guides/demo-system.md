# The demo system

SentinelAI's repository holds no demo code. The demo shop is a separate system in its own
private repository, `sentinel-demo-shop`: five small services, their databases, a traffic
generator, its own OpenTelemetry Collector and the fault hooks. It connects the way any
customer system does, with a project key in its own `.env`.

## What the two sides share

| Shared | Direction | Where it is kept |
|---|---|---|
| Project key (`snt_…`) of the demo project | shop → SentinelAI, with all telemetry | the shop's `.env`; SentinelAI stores only its hash |
| `service-map.json` | loaded once into SentinelAI | the shop's repository |
| `fault-targets.json` | loaded once into SentinelAI | the shop's repository |
| `fault-scenarios.json` | read by a holdout run | the shop's repository |
| `SENTINEL_FAULT_CONTROL_SECRET` | signs SentinelAI's fault requests to the shop | both `.env` files |

The shop never receives `DJANGO_SECRET_KEY` or any other SentinelAI setting. Model features,
incident correlation and the analysis context read the service map; fault experiments may
target only the declared services, and only in the demo project.

## Connect it

1. Start SentinelAI and create a superuser. For fault experiments, set
   `SENTINEL_FAULT_CONTROL_SECRET` (at least 32 characters) in `.env` first.
2. From the shop's folder, load its files and issue a key. `SENTINEL_DIR` is SentinelAI's folder:

   ```bash
   docker compose --project-directory "$SENTINEL_DIR" exec -T api python manage.py load_service_map demo - < sentinel/service-map.json
   docker compose --project-directory "$SENTINEL_DIR" exec -T api python manage.py load_fault_targets - < sentinel/fault-targets.json
   docker compose --project-directory "$SENTINEL_DIR" exec -T api python manage.py bootstrap_demo --issue-key
   ```

   The last command prints the key once. Put it in the shop's `.env`.
3. Start the shop with `docker compose up -d --build`, and its traffic with
   `docker compose --profile workload up -d workload-runner`.

The shop reaches the API at `http://host.docker.internal:8000`. The API accepts that name only
while `SENTINEL_PUBLIC_URL` is a local address.

Each load replaces the previous map or targets and writes an audit entry. A project's map can
also be read and replaced with `GET`/`PUT /api/workspaces/v1/service-map/` (owners and admins).

## Run a fault holdout

```bash
docker compose --project-directory "$SENTINEL_DIR" exec -T api python manage.py run_full_fault_holdout --scenarios - --gap-minutes 80 < sentinel/fault-scenarios.json
```

Every scenario is checked against the declared targets before the first fault starts.

## Moving from the older single repository

Before this split, the demo services ran inside SentinelAI's own Compose project. After updating:

1. `docker compose up -d --build --remove-orphans` in SentinelAI's folder removes the old demo
   containers. SentinelAI's data and models stay in their volumes.
2. Connect the shop as above. Its telemetry reaches the same demo project under the same service
   names, so the active models keep scoring it.
