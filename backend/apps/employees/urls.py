from rest_framework.routers import DefaultRouter
from .views import EmployeeViewSet, AllowanceViewSet, EventViewSet

router = DefaultRouter()
router.register("employees", EmployeeViewSet, basename="employee")
router.register("allowances", AllowanceViewSet, basename="allowance")
router.register("events", EventViewSet, basename="event")
urlpatterns = router.urls
