from django.core.validators import MinValueValidator
from django.db import models
from apps.core.models import TimeStampedModel
from apps.employees.models import Employee


class StatutoryConfig(TimeStampedModel):
    """
    Configurable Kenyan statutory parameters. The administrator can edit these
    to track government changes (PRD: "Rates should be editable"). Only one row
    is `active` at a time; payroll runs snapshot the active config so historical
    payslips never change when rates are later updated.

    Seeded defaults reflect rates current as of 2026 (NSSF Year-4 from Feb 2026,
    SHIF 2.75%, Affordable Housing Levy 1.5%). NSSF, SHIF and AHL are treated as
    allowable deductions, reducing taxable pay before PAYE bands are applied.
    """
    name = models.CharField(max_length=80, default="Default")
    effective_date = models.DateField()
    active = models.BooleanField(default=True)

    # PAYE
    personal_relief = models.DecimalField(max_digits=10, decimal_places=2, default=2400)

    # NSSF (single 6% rate across both tiers; contribution = min(gross, UEL) * rate)
    nssf_rate = models.DecimalField(max_digits=5, decimal_places=4, default=0.06)
    nssf_lower_limit = models.DecimalField(max_digits=12, decimal_places=2, default=9000)   # Tier I ceiling
    nssf_upper_limit = models.DecimalField(max_digits=12, decimal_places=2, default=108000) # Tier II ceiling

    # SHIF (Social Health Insurance Fund) — 2.75% of gross, minimum floor
    shif_rate = models.DecimalField(max_digits=5, decimal_places=4, default=0.0275)
    shif_minimum = models.DecimalField(max_digits=10, decimal_places=2, default=300)

    # Affordable Housing Levy — 1.5% of gross
    housing_levy_rate = models.DecimalField(max_digits=5, decimal_places=4, default=0.015)

    # Overtime: multiplier applied to derived hourly rate (basic / monthly_hours)
    overtime_multiplier = models.DecimalField(max_digits=4, decimal_places=2, default=1.50)
    monthly_hours = models.DecimalField(max_digits=6, decimal_places=2, default=225)

    # Whether casual workers are subject to statutory deductions (usually False)
    apply_statutory_to_casuals = models.BooleanField(default=False)

    class Meta:
        ordering = ("-effective_date",)

    def __str__(self):
        return f"{self.name} (eff. {self.effective_date})"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.active:
            StatutoryConfig.objects.exclude(pk=self.pk).update(active=False)

    @classmethod
    def get_active(cls):
        cfg = cls.objects.filter(active=True).order_by("-effective_date").first()
        if cfg is None:
            from datetime import date
            cfg = cls.objects.create(name="Default", effective_date=date.today(), active=True)
        return cfg


class PayeBand(models.Model):
    """A progressive PAYE band belonging to a StatutoryConfig."""
    config = models.ForeignKey(StatutoryConfig, on_delete=models.CASCADE, related_name="paye_bands")
    order = models.PositiveSmallIntegerField(default=0)
    lower_bound = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    upper_bound = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True,
                                      help_text="Leave blank for the top (open-ended) band.")
    rate = models.DecimalField(max_digits=5, decimal_places=4, help_text="e.g. 0.10 for 10%")

    class Meta:
        ordering = ("order",)

    def __str__(self):
        upper = self.upper_bound or "∞"
        return f"{self.lower_bound}–{upper} @ {self.rate}"


class PayrollPeriod(TimeStampedModel):
    """A monthly payroll run."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PROCESSED = "processed", "Processed"
        FINALIZED = "finalized", "Finalized"

    year = models.PositiveSmallIntegerField()
    month = models.PositiveSmallIntegerField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    config = models.ForeignKey(StatutoryConfig, null=True, on_delete=models.SET_NULL, related_name="periods")
    processed_at = models.DateTimeField(null=True, blank=True)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ("-year", "-month")
        unique_together = ("year", "month")

    def __str__(self):
        return f"{self.year}-{self.month:02d}"

    @property
    def label(self):
        import calendar
        return f"{calendar.month_name[self.month]} {self.year}"


class OtherDeduction(TimeStampedModel):
    """Ad-hoc non-statutory deduction (loan, salary advance, SACCO, etc.)."""
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="other_deductions")
    period = models.ForeignKey(PayrollPeriod, null=True, blank=True, on_delete=models.CASCADE,
                               related_name="other_deductions",
                               help_text="Apply only to this period; blank = applies to every run until removed.")
    name = models.CharField(max_length=80)
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])

    def __str__(self):
        return f"{self.name}: {self.amount}"


class Payslip(TimeStampedModel):
    """Immutable snapshot of one employee's pay for one period."""
    period = models.ForeignKey(PayrollPeriod, on_delete=models.CASCADE, related_name="payslips")
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="payslips")

    days_worked = models.DecimalField(max_digits=5, decimal_places=1, default=0)

    # Earnings
    basic_salary = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    allowances = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    overtime = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    gross_pay = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    # Deductions
    paye = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    nssf = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    shif = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    housing_levy = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    other_deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    net_pay = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    breakdown = models.JSONField(default=dict, blank=True, help_text="Full computation trace for transparency.")
    pdf = models.FileField(upload_to="payslips/%Y/%m/", null=True, blank=True)

    class Meta:
        ordering = ("-period__year", "-period__month", "employee__first_name")
        unique_together = ("period", "employee")

    def __str__(self):
        return f"Payslip {self.employee} {self.period}"
