import csv
from django.db.models import Sum, Count, Q
from django.http import HttpResponse
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.models import record_audit
from apps.employees.models import Employee
from apps.payroll.models import PayrollPeriod, Payslip


def _get_period(request):
    pid = request.query_params.get("period")
    if pid:
        return PayrollPeriod.objects.filter(pk=pid).first()
    return PayrollPeriod.objects.order_by("-year", "-month").first()


class DashboardView(APIView):
    def get(self, request):
        emp = Employee.objects.aggregate(
            permanent=Count("id", filter=Q(employee_type="permanent", employment_status="active")),
            casual=Count("id", filter=Q(employee_type="casual", employment_status="active")),
            total=Count("id", filter=Q(employment_status="active")),
        )
        latest = PayrollPeriod.objects.order_by("-year", "-month").first()
        upcoming = None
        if latest:
            y, m = latest.year, latest.month + 1
            if m > 12:
                y, m = y + 1, 1
            import calendar
            upcoming = f"{calendar.month_name[m]} {y}"
        recent = PayrollPeriod.objects.order_by("-created_at")[:5]
        recent_data = [{
            "id": p.id, "label": p.label, "status": p.status,
            "payslips": p.payslips.count(),
            "total_net": float(p.payslips.aggregate(s=Sum("net_pay"))["s"] or 0),
        } for p in recent]
        return Response({
            "total_employees": emp["permanent"],
            "total_casual_workers": emp["casual"],
            "total_active": emp["total"],
            "current_period": {"label": latest.label, "status": latest.status} if latest else None,
            "upcoming_period": upcoming,
            "recent_activity": recent_data,
        })


class MonthlyPayrollReportView(APIView):
    def get(self, request):
        period = _get_period(request)
        if not period:
            return Response({"period": None, "rows": [], "totals": {}})
        slips = period.payslips.select_related("employee")
        rows = [{
            "employee": s.employee.full_name,
            "employee_number": s.employee.employee_number,
            "gross_pay": float(s.gross_pay),
            "deductions": float(s.total_deductions),
            "net_pay": float(s.net_pay),
        } for s in slips]
        totals = slips.aggregate(gross=Sum("gross_pay"), deductions=Sum("total_deductions"), net=Sum("net_pay"))
        if request.query_params.get("format") == "csv":
            return _csv_response(request, f"monthly_payroll_{period}",
                                 ["Employee", "Employee No.", "Gross Pay", "Deductions", "Net Pay"],
                                 [[r["employee"], r["employee_number"], r["gross_pay"], r["deductions"], r["net_pay"]] for r in rows])
        return Response({"period": period.label, "rows": rows,
                         "totals": {k: float(v or 0) for k, v in totals.items()}})


class CasualWorkerReportView(APIView):
    def get(self, request):
        period = _get_period(request)
        if not period:
            return Response({"period": None, "rows": []})
        slips = period.payslips.select_related("employee").filter(employee__employee_type="casual")
        rows = [{
            "worker": s.employee.full_name,
            "days_worked": float(s.days_worked),
            "daily_rate": float(s.employee.daily_rate),
            "total_pay": float(s.gross_pay),
        } for s in slips]
        if request.query_params.get("format") == "csv":
            return _csv_response(request, f"casual_workers_{period}",
                                 ["Worker", "Days Worked", "Daily Rate", "Total Pay"],
                                 [[r["worker"], r["days_worked"], r["daily_rate"], r["total_pay"]] for r in rows])
        return Response({"period": period.label, "rows": rows})


class StatutoryDeductionReportView(APIView):
    def get(self, request):
        period = _get_period(request)
        if not period:
            return Response({"period": None, "totals": {}, "rows": []})
        slips = period.payslips.select_related("employee")
        rows = [{
            "employee": s.employee.full_name,
            "paye": float(s.paye), "nssf": float(s.nssf),
            "shif": float(s.shif), "housing_levy": float(s.housing_levy),
        } for s in slips]
        totals = slips.aggregate(paye=Sum("paye"), nssf=Sum("nssf"),
                                 shif=Sum("shif"), housing_levy=Sum("housing_levy"))
        if request.query_params.get("format") == "csv":
            return _csv_response(request, f"statutory_{period}",
                                 ["Employee", "PAYE", "NSSF", "SHIF", "Housing Levy"],
                                 [[r["employee"], r["paye"], r["nssf"], r["shif"], r["housing_levy"]] for r in rows])
        return Response({"period": period.label, "rows": rows,
                         "totals": {k: float(v or 0) for k, v in totals.items()}})


def _csv_response(request, name, header, rows):
    record_audit(actor=request.user, action="export", target=name, request=request)
    resp = HttpResponse(content_type="text/csv")
    resp["Content-Disposition"] = f'attachment; filename="{name}.csv"'
    writer = csv.writer(resp)
    writer.writerow(header)
    writer.writerows(rows)
    return resp
