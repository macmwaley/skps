from rest_framework import serializers
from .models import (StatutoryConfig, PayeBand, PayrollPeriod, Payslip, OtherDeduction)


class PayeBandSerializer(serializers.ModelSerializer):
    class Meta:
        model = PayeBand
        fields = ("id", "config", "order", "lower_bound", "upper_bound", "rate")
        extra_kwargs = {"config": {"required": False}}


class StatutoryConfigSerializer(serializers.ModelSerializer):
    paye_bands = PayeBandSerializer(many=True, read_only=True)

    class Meta:
        model = StatutoryConfig
        fields = ("id", "name", "effective_date", "active", "personal_relief",
                  "nssf_rate", "nssf_lower_limit", "nssf_upper_limit",
                  "shif_rate", "shif_minimum", "housing_levy_rate",
                  "overtime_multiplier", "monthly_hours",
                  "apply_statutory_to_casuals", "paye_bands")


class OtherDeductionSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)

    class Meta:
        model = OtherDeduction
        fields = ("id", "employee", "employee_name", "period", "name", "amount")


class PayslipSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_number = serializers.CharField(source="employee.employee_number", read_only=True)
    employee_type = serializers.CharField(source="employee.employee_type", read_only=True)
    period_label = serializers.CharField(source="period.label", read_only=True)
    pdf_url = serializers.SerializerMethodField()

    class Meta:
        model = Payslip
        fields = ("id", "period", "period_label", "employee", "employee_name", "employee_number",
                  "employee_type", "days_worked", "basic_salary", "allowances", "overtime",
                  "gross_pay", "paye", "nssf", "shif", "housing_levy", "other_deductions",
                  "total_deductions", "net_pay", "breakdown", "pdf_url", "created_at")

    def get_pdf_url(self, obj):
        if not obj.pdf:
            return None
        request = self.context.get("request")
        return request.build_absolute_uri(obj.pdf.url) if request else obj.pdf.url


class PayrollPeriodSerializer(serializers.ModelSerializer):
    label = serializers.CharField(read_only=True)
    payslip_count = serializers.IntegerField(source="payslips.count", read_only=True)
    total_net = serializers.SerializerMethodField()

    class Meta:
        model = PayrollPeriod
        fields = ("id", "year", "month", "label", "status", "config", "processed_at",
                  "notes", "payslip_count", "total_net", "created_at")
        read_only_fields = ("status", "processed_at", "config")

    def get_total_net(self, obj):
        from django.db.models import Sum
        return obj.payslips.aggregate(s=Sum("net_pay"))["s"] or 0
