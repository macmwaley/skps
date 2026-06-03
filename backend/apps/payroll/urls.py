from rest_framework.routers import DefaultRouter
from .views import (StatutoryConfigViewSet, PayeBandViewSet, PayrollPeriodViewSet,
                    PayslipViewSet, OtherDeductionViewSet)

router = DefaultRouter()
router.register("statutory-config", StatutoryConfigViewSet, basename="statutory-config")
router.register("paye-bands", PayeBandViewSet, basename="paye-band")
router.register("payroll-periods", PayrollPeriodViewSet, basename="payroll-period")
router.register("payslips", PayslipViewSet, basename="payslip")
router.register("other-deductions", OtherDeductionViewSet, basename="other-deduction")
urlpatterns = router.urls
