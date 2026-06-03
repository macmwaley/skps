from django.contrib import admin
from .models import Employee, Allowance, Event


class AllowanceInline(admin.TabularInline):
    model = Allowance
    extra = 0


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("employee_number", "full_name", "employee_type", "position",
                    "monthly_salary", "daily_rate", "employment_status")
    list_filter = ("employee_type", "employment_status")
    search_fields = ("first_name", "last_name", "employee_number", "national_id")
    inlines = [AllowanceInline]


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("name", "location", "start_date", "end_date")
