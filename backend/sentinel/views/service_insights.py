"""Service page insights: releases with a before/after comparison, and plain checks.

Spec service-page-insights. Both are read-only, workspace-scoped through
``WorkspaceScopedView`` and limited to one service in one environment. Neither returns
instance identities, and nothing here is sent to an external model.
"""

from django.utils import timezone
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from ..auth.permissions import IsDashboardUser
from ..models import DeploymentEvent, TelemetryAggregate
from ..serializers.telemetry import ServiceChecksQuerySerializer, ServiceReleasesQuerySerializer
from ..telemetry_pipeline.service_insights import RELEASES_SCHEMA, list_releases, service_checks
from ..workspaces.resolution import WorkspaceScopedView


def _known_service(environment: str, service: str) -> bool:
    return (
        TelemetryAggregate.objects.filter(environment=environment, service=service).exists()
        or DeploymentEvent.objects.filter(environment=environment, service=service).exists()
    )


class ServiceReleasesView(WorkspaceScopedView):
    permission_classes = [IsDashboardUser]

    def get(self, request):
        serializer = ServiceReleasesQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        environment, service = serializer.validated_data["environment"], serializer.validated_data["service"]
        if not _known_service(environment, service):
            raise NotFound("telemetry_service_not_found")
        return Response({"schema_version": RELEASES_SCHEMA, "results": list_releases(environment, service, timezone.now())})


class ServiceChecksView(WorkspaceScopedView):
    permission_classes = [IsDashboardUser]

    def get(self, request):
        serializer = ServiceChecksQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        scope = serializer.validated_data
        if not _known_service(scope["environment"], scope["service"]):
            raise NotFound("telemetry_service_not_found")
        return Response(service_checks(scope["environment"], scope["service"], scope["start"], scope["end"], timezone.now()))
