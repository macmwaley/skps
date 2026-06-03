from django.http import HttpResponse
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.models import record_audit
from .models import StatutoryConfig, PayeBand, PayrollPeriod, Payslip, OtherDeduction
from .serializers import (StatutoryConfigSerializer, PayeBandSerializer,
                          PayrollPeriodSerializer, PayslipSerializer, OtherDeductionSerializer)
from .services.runner import run_payroll
from .services.pdf import render_payslip_pdf


class StatutoryConfigViewSet(viewsets.ModelViewSet):
    queryset = StatutoryConfig.objects.prefetch_related("paye_bands")
    serializer_class = StatutoryConfigSerializer

    @action(detail=False, methods=["get"])
    def active(self, request):
        cfg = StatutoryConfig.get_active()
        return Response(self.get_serializer(cfg).data)


class PayeBandViewSet(viewsets.ModelViewSet):
    queryset = PayeBand.objects.select_related("config")
    serializer_class = PayeBandSerializer
    filterset_fields = ("config",)


class OtherDeductionViewSet(viewsets.ModelViewSet):
    queryset = OtherDeduction.objects.select_related("employee", "period")
    serializer_class = OtherDeductionSerializer
    filterset_fields = ("employee", "period")


class PayrollPeriodViewSet(viewsets.ModelViewSet):
    queryset = PayrollPeriod.objects.select_related("config").prefetch_related("payslips")
    serializer_class = PayrollPeriodSerializer
    filterset_fields = ("year", "month", "status")
    ordering_fields = ("year", "month")

    @action(detail=True, methods=["post"])
    def run(self, request, pk=None):
        period = self.get_object()
        if period.status == PayrollPeriod.Status.FINALIZED:
            return Response({"detail": "Period is finalized and cannot be re-run."},
                            status=status.HTTP_400_BAD_REQUEST)
        count = run_payroll(period)
        record_audit(actor=request.user, action="payroll_run",
                     target=f"PayrollPeriod {period}", detail={"payslips": count}, request=request)
        return Response({"detail": f"Payroll processed for {period.label}.", "payslips": count})

    @action(detail=True, methods=["post"])
    def finalize(self, request, pk=None):
        period = self.get_object()
        if period.status != PayrollPeriod.Status.PROCESSED:
            return Response({"detail": "Only processed periods can be finalized."},
                            status=status.HTTP_400_BAD_REQUEST)
        period.status = PayrollPeriod.Status.FINALIZED
        period.save(update_fields=["status"])
        record_audit(actor=request.user, action="payroll_finalize",
                     target=f"PayrollPeriod {period}", request=request)
        return Response({"detail": f"{period.label} finalized."})


class PayslipViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Payslip.objects.select_related("employee", "period")
    serializer_class = PayslipSerializer
    filterset_fields = ("period", "employee", "employee__employee_type")
    search_fields = ("employee__first_name", "employee__last_name", "employee__employee_number")
    ordering_fields = ("net_pay", "created_at")

    @action(detail=True, methods=["get"])
    def pdf(self, request, pk=None):
        payslip = self.get_object()
        pdf_bytes = payslip.pdf.read() if payslip.pdf else render_payslip_pdf(payslip)
        record_audit(actor=request.user, action="payslip",
                     target=f"Payslip#{payslip.id}", request=request)
        resp = HttpResponse(pdf_bytes, content_type="application/pdf")
        resp["Content-Disposition"] = (
            f'inline; filename="payslip_{payslip.employee.employee_number}_{payslip.period}.pdf"')
        return resp
