from django_filters import rest_framework as filters
from .models import Employee


class EmployeeFilter(filters.FilterSet):
    class Meta:
        model = Employee
        fields = ("employee_type", "employment_status", "assigned_event")
