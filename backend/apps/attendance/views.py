from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.core.models import record_audit
from .models import Attendance
from .serializers import AttendanceSerializer, BulkAttendanceSerializer
from .filters import AttendanceFilter


class AttendanceViewSet(viewsets.ModelViewSet):
    queryset = Attendance.objects.select_related("employee", "event")
    serializer_class = AttendanceSerializer
    filterset_class = AttendanceFilter
    search_fields = ("employee__first_name", "employee__last_name")
    ordering_fields = ("date",)

    @action(detail=False, methods=["post"], url_path="bulk")
    def bulk(self, request):
        serializer = BulkAttendanceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        objs = serializer.save()
        record_audit(actor=request.user, action="create",
                     target=f"Attendance bulk {serializer.validated_data['date']}",
                     detail={"count": len(objs)}, request=request)
        return Response({"created": len(objs)}, status=status.HTTP_201_CREATED)
