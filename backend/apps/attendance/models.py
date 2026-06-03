from django.db import models
from apps.core.models import TimeStampedModel
from apps.employees.models import Employee, Event


class Attendance(TimeStampedModel):
    """One row per employee per day. Used by the payroll engine to pro-rate pay."""

    class Status(models.TextChoices):
        PRESENT = "present", "Present"
        ABSENT = "absent", "Absent"
        HALF_DAY = "half_day", "Half Day"

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="attendance_records")
    date = models.DateField(db_index=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PRESENT)
    event = models.ForeignKey(Event, null=True, blank=True, on_delete=models.SET_NULL, related_name="attendance_records")
    approved = models.BooleanField(default=True, help_text="Casual workdays must be approved to be paid.")
    overtime_hours = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    notes = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ("-date",)
        unique_together = ("employee", "date")
        indexes = [models.Index(fields=["date", "status"])]

    def __str__(self):
        return f"{self.employee} — {self.date} ({self.status})"

    @property
    def day_fraction(self):
        """Portion of a day worked, for pro-rating casual pay."""
        if self.status == self.Status.PRESENT:
            return 1.0
        if self.status == self.Status.HALF_DAY:
            return 0.5
        return 0.0
