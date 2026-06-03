from rest_framework import viewsets
from apps.core.models import record_audit
from .models import Employee, Allowance, Event
from .serializers import EmployeeSerializer, AllowanceSerializer, EventSerializer
from .filters import EmployeeFilter


def _next_employee_number(prefix):
    last = Employee.objects.filter(employee_number__startswith=prefix).order_by("-employee_number").first()
    seq = 1
    if last:
        try:
            seq = int(last.employee_number.replace(prefix, "")) + 1
        except ValueError:
            seq = Employee.objects.count() + 1
    return f"{prefix}{seq:04d}"


class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.prefetch_related("allowances").select_related("assigned_event")
    serializer_class = EmployeeSerializer
    filterset_class = EmployeeFilter
    search_fields = ("first_name", "last_name", "employee_number", "national_id", "phone_number")
    ordering_fields = ("first_name", "last_name", "monthly_salary", "created_at")

    def perform_create(self, serializer):
        if not serializer.validated_data.get("employee_number"):
            etype = serializer.validated_data.get("employee_type", Employee.Type.PERMANENT)
            prefix = "EMP" if etype == Employee.Type.PERMANENT else "CAS"
            serializer.save(employee_number=_next_employee_number(prefix))
        else:
            serializer.save()
        record_audit(actor=self.request.user, action="create",
                     target=f"Employee#{serializer.instance.id}", request=self.request)

    def perform_update(self, serializer):
        serializer.save()
        record_audit(actor=self.request.user, action="update",
                     target=f"Employee#{serializer.instance.id}", request=self.request)

    def perform_destroy(self, instance):
        record_audit(actor=self.request.user, action="delete",
                     target=f"Employee#{instance.id}", detail={"name": instance.full_name}, request=self.request)
        instance.delete()


class AllowanceViewSet(viewsets.ModelViewSet):
    queryset = Allowance.objects.select_related("employee")
    serializer_class = AllowanceSerializer
    filterset_fields = ("employee",)


class EventViewSet(viewsets.ModelViewSet):
    queryset = Event.objects.all()
    serializer_class = EventSerializer
    search_fields = ("name", "location")
