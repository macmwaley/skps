from rest_framework import viewsets, mixins
from .models import AuditLog
from .serializers import AuditLogSerializer


class AuditLogViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """Read-only audit trail for the administrator."""
    queryset = AuditLog.objects.select_related("actor").all()
    serializer_class = AuditLogSerializer
    search_fields = ("target", "action")
    ordering_fields = ("created_at",)
