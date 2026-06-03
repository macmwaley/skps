from django_filters import rest_framework as filters
from .models import Attendance


class AttendanceFilter(filters.FilterSet):
    date_from = filters.DateFilter(field_name="date", lookup_expr="gte")
    date_to = filters.DateFilter(field_name="date", lookup_expr="lte")
    month = filters.NumberFilter(field_name="date__month")
    year = filters.NumberFilter(field_name="date__year")

    class Meta:
        model = Attendance
        fields = ("employee", "status", "event", "approved", "date_from", "date_to", "month", "year")
