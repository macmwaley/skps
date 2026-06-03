"""
Seed the database with a working demo:
  - admin user (admin / Admin@12345)
  - active StatutoryConfig + Kenyan PAYE bands (2025/2026)
  - permanent staff, casual workers, an event
  - one month of attendance
  - a processed payroll period with payslips
Run:  python manage.py seed_data
"""
import datetime as dt
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.employees.models import Employee, Allowance, Event
from apps.attendance.models import Attendance
from apps.payroll.models import StatutoryConfig, PayeBand, PayrollPeriod
from apps.payroll.services.runner import run_payroll

User = get_user_model()

PAYE_BANDS = [  # monthly bands, Finance Act 2023 (current 2025/2026)
    (0, 24000, "0.10"),
    (24000, 32333, "0.25"),
    (32333, 500000, "0.30"),
    (500000, 800000, "0.325"),
    (800000, None, "0.35"),
]


class Command(BaseCommand):
    help = "Seed demo data for the payroll system."

    @transaction.atomic
    def handle(self, *args, **opts):
        # --- Admin ---
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser(
                username="admin", email="admin@superkids.co.ke",
                password="Admin@12345", first_name="System", last_name="Administrator", role="admin")
            self.stdout.write(self.style.SUCCESS("Created admin (admin / Admin@12345)"))

        # --- Statutory config ---
        cfg, created = StatutoryConfig.objects.get_or_create(
            name="Kenya 2026", defaults={"effective_date": dt.date(2026, 2, 1), "active": True})
        if created or not cfg.paye_bands.exists():
            cfg.paye_bands.all().delete()
            for i, (lo, hi, rate) in enumerate(PAYE_BANDS):
                PayeBand.objects.create(config=cfg, order=i, lower_bound=lo,
                                        upper_bound=hi, rate=Decimal(rate))
            self.stdout.write(self.style.SUCCESS("Created statutory config + PAYE bands"))

        # --- Event ---
        event, _ = Event.objects.get_or_create(
            name="Kids Carnival 2026", defaults={"location": "Nairobi", "start_date": dt.date(2026, 5, 10)})

        # --- Permanent employees ---
        perm = [
            ("Brian", "Otieno", "Events Manager", 120000, "A001234567B", [("House", 20000, True), ("Transport", 10000, False)]),
            ("Faith", "Wanjiru", "Lead Entertainer", 65000, "A002345678C", [("Airtime", 3000, True)]),
            ("Kevin", "Mutua", "Sound Technician", 45000, "A003456789D", []),
            ("Mercy", "Achieng", "Administrator", 38000, "A004567890E", []),
        ]
        permanent_objs = []
        for i, (fn, ln, pos, sal, pin, allowances) in enumerate(perm, 1):
            e, _ = Employee.objects.get_or_create(
                employee_number=f"EMP{i:04d}",
                defaults=dict(employee_type="permanent", first_name=fn, last_name=ln,
                              position=pos, monthly_salary=sal, kra_pin=pin,
                              phone_number=f"0712{i:06d}", national_id=f"3000{i:04d}",
                              nssf_number=f"NSSF{i:04d}", shif_number=f"SHIF{i:04d}",
                              bank_name="Equity Bank", bank_account=f"01001{i:06d}",
                              employment_date=dt.date(2024, 1, 15), employment_status="active"))
            for an, amt, tax in allowances:
                Allowance.objects.get_or_create(employee=e, name=an, defaults={"amount": amt, "taxable": tax})
            permanent_objs.append(e)

        # --- Casual workers ---
        casual = [("Daniel", "Kiprop", 1500), ("Aisha", "Hassan", 1200), ("Peter", "Njoroge", 1500)]
        casual_objs = []
        for i, (fn, ln, rate) in enumerate(casual, 1):
            e, _ = Employee.objects.get_or_create(
                employee_number=f"CAS{i:04d}",
                defaults=dict(employee_type="casual", first_name=fn, last_name=ln,
                              daily_rate=rate, phone_number=f"0722{i:06d}",
                              national_id=f"4000{i:04d}", assigned_event=event,
                              employment_status="active"))
            casual_objs.append(e)

        # --- Attendance (May 2026) ---
        for e in permanent_objs:
            for d in range(1, 6):  # a little overtime sample
                Attendance.objects.get_or_create(employee=e, date=dt.date(2026, 5, d),
                                                  defaults={"status": "present", "overtime_hours": 2 if d == 1 else 0})
        for e in casual_objs:
            for d in (10, 11, 12):
                Attendance.objects.get_or_create(employee=e, date=dt.date(2026, 5, d),
                                                  defaults={"status": "present", "approved": True, "event": event})

        # --- Payroll period + run ---
        period, _ = PayrollPeriod.objects.get_or_create(year=2026, month=5, defaults={"config": cfg})
        count = run_payroll(period)
        self.stdout.write(self.style.SUCCESS(f"Processed payroll for {period.label}: {count} payslips"))
        self.stdout.write(self.style.SUCCESS("Seed complete."))
