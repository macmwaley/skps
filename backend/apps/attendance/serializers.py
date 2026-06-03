from rest_framework import serializers
from .models import Attendance


class AttendanceSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_type = serializers.CharField(source="employee.employee_type", read_only=True)

    class Meta:
        model = Attendance
        fields = ("id", "employee", "employee_name", "employee_type", "date", "status",
                  "event", "approved", "overtime_hours", "notes", "created_at")
        read_only_fields = ("id", "created_at")


class BulkAttendanceSerializer(serializers.Serializer):
    """Mark attendance for many employees on a single date in one request."""
    date = serializers.DateField()
    records = serializers.ListField(child=serializers.DictField())

    def create(self, validated_data):
        date = validated_data["date"]
        created = []
        for row in validated_data["records"]:
            obj, _ = Attendance.objects.update_or_create(
                employee_id=row["employee"], date=date,
                defaults={
                    "status": row.get("status", Attendance.Status.PRESENT),
                    "approved": row.get("approved", True),
                    "overtime_hours": row.get("overtime_hours", 0),
                    "event_id": row.get("event"),
                    "notes": row.get("notes", ""),
                },
            )
            created.append(obj)
        return created
