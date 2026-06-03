"""Orchestrates a payroll run for a period: builds/refreshes a Payslip per active employee."""
from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.employees.models import Employee
from apps.attendance.models import Attendance
from ..models import Payslip, OtherDeduction, StatutoryConfig
from .calculator import compute_payslip
from .pdf import render_payslip_pdf


def _attendance_for(employee, period):
    return Attendance.objects.filter(
        employee=employee, date__year=period.year, date__month=period.month)


def _other_deductions_for(employee, period):
    # Per-period deductions plus standing (period-less) ones.
    return OtherDeduction.objects.filter(employee=employee).filter(
        Q(period=period) | Q(period__isnull=True))


@transaction.atomic
def run_payroll(period, *, generate_pdf=True):
    """Create or update payslips for every active employee in the period."""
    config = period.config or StatutoryConfig.get_active()
    period.config = config

    employees = (Employee.objects
                 .filter(employment_status=Employee.Status.ACTIVE)
                 .prefetch_related("allowances"))
    created = 0
    for emp in employees:
        att = list(_attendance_for(emp, period))
        # Casual workers with no approved attendance have nothing to pay — skip.
        if emp.employee_type == Employee.Type.CASUAL and not any(a.approved and a.day_fraction > 0 for a in att):
            continue
        others = list(_other_deductions_for(emp, period))
        figures = compute_payslip(emp, period, config, attendance_qs=att, other_deductions=others)

        payslip, _ = Payslip.objects.update_or_create(
            period=period, employee=emp,
            defaults={
                "days_worked": figures["days_worked"],
                "basic_salary": figures["basic_salary"],
                "allowances": figures["allowances"],
                "overtime": figures["overtime"],
                "gross_pay": figures["gross_pay"],
                "paye": figures["paye"],
                "nssf": figures["nssf"],
                "shif": figures["shif"],
                "housing_levy": figures["housing_levy"],
                "other_deductions": figures["other_deductions"],
                "total_deductions": figures["total_deductions"],
                "net_pay": figures["net_pay"],
                "breakdown": figures["breakdown"],
            },
        )
        if generate_pdf:
            pdf_bytes = render_payslip_pdf(payslip)
            payslip.pdf.save(f"payslip_{emp.employee_number}_{period}.pdf",
                             ContentFile(pdf_bytes), save=True)
        created += 1

    period.status = period.Status.PROCESSED
    period.processed_at = timezone.now()
    period.save(update_fields=["status", "processed_at", "config"])
    return created
