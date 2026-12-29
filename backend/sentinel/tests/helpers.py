from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import AccessToken


def create_superuser(email="admin@example.test", password="LocalPassword-123!"):
    return get_user_model().objects.create_superuser(
        username=email,
        email=email,
        password=password,
    )


def bearer_token(user):
    return f"Bearer {AccessToken.for_user(user)}"


# The demo stack's declared service map, as its own repository ships it. Fixtures may name the
# demo services; product code may not (spec demo-services-decoupling).
DEMO_SERVICE_MAP = [
    {"service": "orders-api", "depends_on": ["payments-api"]},
    {"service": "payments-api", "depends_on": ["inventory-api"]},
    {"service": "inventory-api", "depends_on": ["notifications-api"]},
    {"service": "notifications-api", "depends_on": ["reporting-worker"]},
    {"service": "reporting-worker", "depends_on": []},
]


def seed_demo_service_map(workspace=None):
    from sentinel.workspaces.scope import demo_workspace
    from sentinel.workspaces.service_map import replace_service_map

    return replace_service_map(workspace or demo_workspace(), DEMO_SERVICE_MAP)


_EVERY_SERVICE = ["cpu_spike", "database_slowdown", "error_burst", "high_latency", "memory_pressure"]
# The demo stack's declared fault targets, as its own repository ships them.
DEMO_FAULT_TARGETS = [
    {"service": "orders-api", "control_url": "http://orders-api:8080", "fault_types": _EVERY_SERVICE},
    {"service": "payments-api", "control_url": "http://payments-api:8080", "fault_types": _EVERY_SERVICE},
    {"service": "inventory-api", "control_url": "http://inventory-api:8080", "fault_types": [*_EVERY_SERVICE, "database_load"]},
    {"service": "notifications-api", "control_url": "http://notifications-api:8080", "fault_types": _EVERY_SERVICE},
    {"service": "reporting-worker", "control_url": "http://reporting-worker:8080",
     "fault_types": [*_EVERY_SERVICE, "queue_backlog", "task_failure"]},
]


# The demo stack's declared holdout scenarios, as its own repository ships them.
DEMO_FAULT_SCENARIOS = [
    {"name": "high_latency", "fault_type": "high_latency", "service": "payments-api", "url": "http://payments-api:8080/v1/authorizations/", "parameters": {"delay_ms": 500}},
    {"name": "error_burst", "fault_type": "error_burst", "service": "notifications-api", "url": "http://notifications-api:8080/v1/notifications/", "parameters": {"error_probability": 1.0}},
    {"name": "database_slowdown", "fault_type": "database_slowdown", "service": "inventory-api", "url": "http://inventory-api:8080/v1/stock/", "parameters": {"delay_ms": 400}},
    {"name": "queue_backlog", "fault_type": "queue_backlog", "service": "reporting-worker", "url": "http://reporting-worker:8080/v1/reports/", "parameters": {"delay_ms": 5000}},
    {"name": "cpu_spike", "fault_type": "cpu_spike", "service": "orders-api", "url": "http://orders-api:8080/v1/orders/", "parameters": {"burn_ms": 400}},
    {"name": "database_load", "fault_type": "database_load", "service": "inventory-api", "url": "http://inventory-api:8080/v1/stock/", "parameters": {"query_count": 50}},
    {"name": "memory_pressure", "fault_type": "memory_pressure", "service": "payments-api", "url": "http://payments-api:8080/v1/authorizations/", "parameters": {"memory_mb": 32}},
    {"name": "task_failure", "fault_type": "task_failure", "service": "reporting-worker", "url": "http://reporting-worker:8080/v1/reports/", "parameters": {"error_probability": 1.0}},
]


def demo_key_headers():
    """The header a monitored system sends: a workspace ingestion key, here the demo project's."""

    from sentinel.models import IngestionKey
    from sentinel.workspaces.scope import demo_workspace

    return {"HTTP_AUTHORIZATION": f"Bearer {IngestionKey.issue(demo_workspace())[1]}"}


def seed_demo_fault_targets():
    from sentinel.faults.targets import replace_fault_targets
    from sentinel.workspaces.scope import demo_workspace

    return replace_fault_targets(demo_workspace(), DEMO_FAULT_TARGETS)
