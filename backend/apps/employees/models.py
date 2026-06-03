from django.core.validators import MinValueValidator
from django.db import models
from apps.core.models import TimeStampedModel


class Event(TimeStampedModel):
    """An event/gig that casual workers can be assigned to."""
    name = models.CharField(max_length=150)
    location = models.CharField(max_length=150, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ("-start_date", "name")

    def __str__(self):
        return self.name


class Employee(TimeStampedModel):
    """
    Unified worker record. `employee_type` discriminates permanent staff from
    casual event workers. Type-specific fields are nullable and validated at the
    serializer layer so a single table keeps attendance/payroll relations simple.
    """

    class Type(models.TextChoices):
        PERMANENT = "permanent", "Permanent"
        CASUAL = "casual", "Casual"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"
        TERMINATED = "terminated", "Terminated"

    employee_number = models.CharField(max_length=20, unique=True, db_index=True)
    employee_type = models.CharField(max_length=10, choices=Type.choices, default=Type.PERMANENT)

    # Identity (both types)
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80)
    national_id = models.CharField(max_length=20, blank=True)
    phone_number = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)

    # Permanent-only statutory identifiers
    kra_pin = models.CharField(max_length=20, blank=True)
    nssf_number = models.CharField(max_length=30, blank=True)
    shif_number = models.CharField(max_length=30, blank=True)

    # Compensation
    position = models.CharField(max_length=100, blank=True)
    monthly_salary = models.DecimalField(
        max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)],
        help_text="Gross monthly basic salary (permanent staff).")
    daily_rate = models.DecimalField(
        max_digits=10, decimal_places=2, default=0, validators=[MinValueValidator(0)],
        help_text="Pay per approved workday (casual workers).")

    # Banking (permanent)
    bank_name = models.CharField(max_length=100, blank=True)
    bank_account = models.CharField(max_length=40, blank=True)

    # Lifecycle
    employment_date = models.DateField(null=True, blank=True)
    employment_status = models.CharField(max_length=12, choices=Status.choices, default=Status.ACTIVE)

    # Casual assignment
    assigned_event = models.ForeignKey(
        Event, null=True, blank=True, on_delete=models.SET_NULL, related_name="workers")

    class Meta:
        ordering = ("employee_type", "first_name", "last_name")

    def __str__(self):
        return f"{self.full_name} ({self.employee_number})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def is_permanent(self):
        return self.employee_type == self.Type.PERMANENT


class Allowance(TimeStampedModel):
    """Recurring monthly allowance attached to a permanent employee."""
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="allowances")
    name = models.CharField(max_length=80)
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    taxable = models.BooleanField(default=True, help_text="Included in taxable pay for PAYE.")

    def __str__(self):
        return f"{self.name}: {self.amount}"
