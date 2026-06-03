from django.contrib import admin
from .models import StatutoryConfig, PayeBand, PayrollPeriod, Payslip, OtherDeduction


class PayeBandInline(admin.TabularInline):
    model = PayeBand
    extra = 0


@admin.register(StatutoryConfig)
class StatutoryConfigAdmin(admin.ModelAdmin):
    list_display = ("name", "effective_date", "active", "personal_relief", "shif_rate", "housing_levy_rate")
    inlines = [PayeBandInline]


@admin.register(PayrollPeriod)
class PayrollPeriodAdmin(admin.ModelAdmin):
    list_display = ("__str__", "label", "status", "processed_at")
    list_filter = ("status", "year")


@admin.register(Payslip)
class PayslipAdmin(admin.ModelAdmin):
    list_display = ("employee", "period", "gross_pay", "total_deductions", "net_pay")
    list_filter = ("period",)
    search_fields = ("employee__first_name", "employee__last_name")


admin.site.register(OtherDeduction)
