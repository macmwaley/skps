from django.urls import path
from .views import (DashboardView, MonthlyPayrollReportView,
                    CasualWorkerReportView, StatutoryDeductionReportView)

urlpatterns = [
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("reports/monthly-payroll/", MonthlyPayrollReportView.as_view(), name="report-monthly"),
    path("reports/casual-workers/", CasualWorkerReportView.as_view(), name="report-casual"),
    path("reports/statutory/", StatutoryDeductionReportView.as_view(), name="report-statutory"),
]
