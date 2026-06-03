"""
Kenyan payroll calculation engine.

Calculation order (modern Kenyan rules, 2025/2026):
    1. Gross pay = basic + taxable/non-taxable allowances + overtime
    2. NSSF  = min(gross, NSSF upper limit) * rate   (split into Tier I / Tier II)
    3. SHIF  = max(gross * shif_rate, shif_minimum)
    4. AHL   = gross * housing_levy_rate
    5. Taxable pay = gross - NSSF - SHIF - AHL        (all allowable deductions)
    6. PAYE before relief = progressive bands applied to taxable pay
    7. PAYE = max(0, PAYE_before_relief - personal_relief)
    8. Net  = gross - (PAYE + NSSF + SHIF + AHL + other deductions)

All rates come from the StatutoryConfig snapshot, so the engine has no hard-coded
government figures — only the arithmetic. This keeps it correct as rates change.
"""
from decimal import Decimal, ROUND_HALF_UP

TWO = Decimal("0.01")


def _money(value):
    return Decimal(value).quantize(TWO, rounding=ROUND_HALF_UP)


def compute_paye_on_taxable(taxable, bands, personal_relief):
    """Apply progressive bands to taxable pay, then subtract personal relief."""
    taxable = Decimal(taxable)
    if taxable <= 0:
        return _money(0), []
    tax = Decimal(0)
    trace = []
    for band in bands:
        lower = Decimal(band.lower_bound)
        upper = Decimal(band.upper_bound) if band.upper_bound is not None else None
        if taxable <= lower:
            break
        ceiling = taxable if upper is None else min(taxable, upper)
        slice_amount = ceiling - lower
        if slice_amount <= 0:
            continue
        band_tax = slice_amount * Decimal(band.rate)
        tax += band_tax
        trace.append({
            "band": f"{lower}–{upper if upper is not None else '∞'}",
            "rate": float(band.rate),
            "amount_in_band": float(_money(slice_amount)),
            "tax": float(_money(band_tax)),
        })
        if upper is None or taxable <= upper:
            break
    paye = tax - Decimal(personal_relief)
    return _money(max(paye, Decimal(0))), trace


def compute_nssf(gross, config):
    """6% of pensionable pay capped at the upper limit, split across tiers."""
    gross = Decimal(gross)
    rate = Decimal(config.nssf_rate)
    lel = Decimal(config.nssf_lower_limit)
    uel = Decimal(config.nssf_upper_limit)
    tier1 = min(gross, lel) * rate
    tier2 = (min(gross, uel) - lel) * rate if gross > lel else Decimal(0)
    total = tier1 + max(tier2, Decimal(0))
    return _money(total), {"tier_1": float(_money(tier1)), "tier_2": float(_money(max(tier2, 0)))}


def compute_payslip(employee, period, config, *, attendance_qs=None, other_deductions=None):
    """
    Pure function: returns a dict of computed figures for one employee/period.
    `attendance_qs` is this employee's attendance rows within the period.
    `other_deductions` is a list/iterable of OtherDeduction for this run.
    """
    from apps.employees.models import Employee

    bands = list(config.paye_bands.all())
    other_total = sum((Decimal(d.amount) for d in (other_deductions or [])), Decimal(0))

    if employee.employee_type == Employee.Type.CASUAL:
        days = Decimal(0)
        if attendance_qs is not None:
            for rec in attendance_qs:
                if rec.approved:
                    days += Decimal(str(rec.day_fraction))
        gross = _money(Decimal(employee.daily_rate) * days)
        result = {
            "days_worked": float(days), "basic_salary": float(gross), "allowances": 0.0,
            "overtime": 0.0, "gross_pay": float(gross),
            "paye": 0.0, "nssf": 0.0, "shif": 0.0, "housing_levy": 0.0,
        }
        if config.apply_statutory_to_casuals:
            nssf, nssf_trace = compute_nssf(gross, config)
            shif = _money(max(gross * Decimal(config.shif_rate), Decimal(config.shif_minimum)))
            ahl = _money(gross * Decimal(config.housing_levy_rate))
            taxable = gross - nssf - shif - ahl
            paye, paye_trace = compute_paye_on_taxable(taxable, bands, config.personal_relief)
            result.update({"paye": float(paye), "nssf": float(nssf), "shif": float(shif),
                           "housing_levy": float(ahl)})
        statutory = Decimal(str(result["paye"])) + Decimal(str(result["nssf"])) \
            + Decimal(str(result["shif"])) + Decimal(str(result["housing_levy"]))
        total_ded = _money(statutory + other_total)
        net = _money(gross - total_ded)
        result.update({
            "other_deductions": float(_money(other_total)),
            "total_deductions": float(total_ded), "net_pay": float(net),
            "breakdown": {"type": "casual", "daily_rate": float(employee.daily_rate),
                          "days_worked": float(days)},
        })
        return result

    # --- Permanent employee ---
    basic = Decimal(employee.monthly_salary)
    allowances = sum((Decimal(a.amount) for a in employee.allowances.all()), Decimal(0))

    overtime_hours = Decimal(0)
    if attendance_qs is not None:
        for rec in attendance_qs:
            overtime_hours += Decimal(rec.overtime_hours or 0)
    hourly = (basic / Decimal(config.monthly_hours)) if config.monthly_hours else Decimal(0)
    overtime = _money(overtime_hours * hourly * Decimal(config.overtime_multiplier))

    gross = _money(basic + allowances + overtime)

    nssf, nssf_trace = compute_nssf(gross, config)
    shif = _money(max(gross * Decimal(config.shif_rate), Decimal(config.shif_minimum)))
    ahl = _money(gross * Decimal(config.housing_levy_rate))
    taxable = gross - nssf - shif - ahl
    paye, paye_trace = compute_paye_on_taxable(taxable, bands, config.personal_relief)

    statutory = paye + nssf + shif + ahl
    total_ded = _money(statutory + other_total)
    net = _money(gross - total_ded)

    return {
        "days_worked": 0.0,
        "basic_salary": float(_money(basic)),
        "allowances": float(_money(allowances)),
        "overtime": float(overtime),
        "gross_pay": float(gross),
        "paye": float(paye),
        "nssf": float(nssf),
        "shif": float(shif),
        "housing_levy": float(ahl),
        "other_deductions": float(_money(other_total)),
        "total_deductions": float(total_ded),
        "net_pay": float(net),
        "breakdown": {
            "type": "permanent",
            "taxable_pay": float(_money(taxable)),
            "nssf_tiers": nssf_trace,
            "paye_bands": paye_trace,
            "personal_relief": float(config.personal_relief),
            "overtime_hours": float(overtime_hours),
        },
    }
