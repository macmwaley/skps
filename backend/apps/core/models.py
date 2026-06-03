from django.conf import settings
from django.db import models


class TimeStampedModel(models.Model):
    """Abstract base giving every row created/updated audit timestamps."""
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class AuditLog(models.Model):
    """Append-only trail. Payroll generation and sensitive actions are logged here."""

    class Action(models.TextChoices):
        LOGIN = "login", "Login"
        CREATE = "create", "Create"
        UPDATE = "update", "Update"
        DELETE = "delete", "Delete"
        PAYROLL_RUN = "payroll_run", "Payroll Run"
        PAYROLL_FINALIZE = "payroll_finalize", "Payroll Finalize"
        PAYSLIP = "payslip", "Payslip Generated"
        EXPORT = "export", "Report Export"

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="audit_logs",
    )
    action = models.CharField(max_length=32, choices=Action.choices)
    target = models.CharField(max_length=120, blank=True, help_text="e.g. Employee#12 / PayrollPeriod 2026-05")
    detail = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.action} by {self.actor}"


def record_audit(*, actor=None, action, target="", detail=None, request=None):
    """Helper used across apps to write an audit entry."""
    ip = None
    if request is not None:
        ip = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or request.META.get("REMOTE_ADDR")
    return AuditLog.objects.create(
        actor=actor, action=action, target=target or "",
        detail=detail or {}, ip_address=ip,
    )
