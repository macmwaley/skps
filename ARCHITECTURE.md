# Architecture

## 1. System overview

The system is a two-tier application:

```
┌──────────────────────────┐         HTTPS / JSON          ┌───────────────────────────┐
│   React + Vite SPA        │  ───────────────────────────▶ │   Django REST Framework    │
│   (Tailwind CSS)          │   JWT Bearer auth             │   API  (/api/v1/…)         │
│                           │ ◀─────────────────────────── │                            │
│  • Auth context + axios   │                               │  • App-per-domain          │
│    (transparent refresh)  │                               │  • Service layer (payroll) │
│  • Protected routing      │                               │  • DRF viewsets/serializers│
└──────────────────────────┘                               └─────────────┬─────────────┘
                                                                          │ ORM
                                                                          ▼
                                                            ┌───────────────────────────┐
                                                            │   PostgreSQL               │
                                                            │   (SQLite for local demo)  │
                                                            └───────────────────────────┘
                                                            Generated payslip PDFs → media/
```

The frontend is a single-page application that talks to a versioned REST API
(`/api/v1/`). Authentication uses JSON Web Tokens (access + refresh); the SPA stores
tokens in `localStorage` and an axios interceptor transparently refreshes the access
token on a `401`. All API access requires the administrator role.

## 2. Clean architecture principles applied

The backend separates concerns into clear layers so that business rules do not leak
into framework or presentation code:

- **Domain models** (`models.py`) — persistence and invariants only.
- **Service layer** (`apps/payroll/services/`) — the payroll *business logic* lives here,
  independent of HTTP and (mostly) of the ORM:
  - `calculator.py` — **pure functions** that compute a payslip from plain inputs and a
    rates object. No database access, no Django request — fully unit-testable, and the
    single source of truth for "how pay is computed".
  - `pdf.py` — payslip PDF rendering (ReportLab), isolated from views.
  - `runner.py` — orchestrates a payroll run inside a transaction: gathers employees and
    attendance, calls the calculator, persists immutable `Payslip` snapshots, renders PDFs.
- **Presentation** (`serializers.py`, `views.py`, `urls.py`) — DRF translates HTTP ⇄ domain.
  Views stay thin; they validate, delegate to services, and serialize.
- **Cross-cutting** (`apps/core`) — abstract `TimeStampedModel`, the `AuditLog` and its
  `record_audit()` helper, shared by every app.

Key consequence: **no statutory figure is hard-coded in the calculation engine.** The
engine only performs arithmetic against a `StatutoryConfig` row, so rate changes are a
data edit (Settings screen), never a code change. Each `PayrollPeriod` records *which*
config it used, so finalized payslips are historically accurate forever.

## 3. Backend app structure

```
backend/
├── config/                 project config (settings, root urls, wsgi/asgi)
│   ├── settings.py         env-driven; PostgreSQL default, SQLite opt-in; JWT; CORS; TZ=Africa/Nairobi
│   └── urls.py             /api/v1 namespace, auth routes, per-app includes, media in DEBUG
├── apps/
│   ├── core/               TimeStampedModel, AuditLog, record_audit(), audit-log API (read-only)
│   ├── accounts/           custom User (role field), JWT login/me/logout/change-password, IsAdministrator perm
│   ├── employees/          Event, Employee (unified permanent+casual), Allowance + CRUD APIs
│   ├── attendance/         Attendance model, bulk-marking endpoint, month/date filters
│   ├── payroll/            StatutoryConfig, PayeBand, PayrollPeriod, OtherDeduction, Payslip
│   │   ├── services/       calculator.py · pdf.py · runner.py  (clean business layer)
│   │   └── management/commands/seed_data.py
│   └── reports/            dashboard + 3 reports (CSV export), no models
├── manage.py
├── requirements.txt
└── .env.example
```

## 4. Frontend structure

```
frontend/
├── index.html
├── vite.config.js          dev server :5173, proxies /api + /media → :8000
├── tailwind.config.js      brand palette, Inter font
├── src/
│   ├── main.jsx            BrowserRouter + AuthProvider
│   ├── App.jsx             route table (all pages wrapped in ProtectedRoute + Layout)
│   ├── api/
│   │   ├── client.js       axios instance, token storage, transparent 401 refresh
│   │   └── endpoints.js    typed API surface (auth, employees, attendance, payroll, config, reports)
│   ├── context/AuthContext.jsx
│   ├── components/         Layout (sidebar), ProtectedRoute, ui/Misc (Card, StatCard, Badge, Modal…)
│   ├── pages/              Login, Dashboard, Employees, Attendance, Payroll, PayrollDetail,
│   │                       Reports, Settings, AuditLogs
│   └── lib/format.js       KES currency + number formatting helpers
```

## 5. Database schema

### accounts_user
Custom user extending Django's `AbstractUser`. Adds `role` (default `admin`) and
`phone_number`. Passwords are hashed by Django (PBKDF2). `is_administrator` property
drives the `IsAdministrator` permission used as the default on every API view.

### employees_event
`name`, `location`, `start_date`, `end_date`, `notes`. Casual workers are assigned to events.

### employees_employee  (unified model, discriminated by `employee_type`)
Common: `employee_number` (auto `EMP0001` / `CAS0001`), `employee_type`
(`permanent|casual`), `first_name`, `last_name`, `national_id`, `phone_number`, `email`,
`employment_status` (`active|inactive|terminated`), timestamps.
Permanent-only: `kra_pin`, `nssf_number`, `shif_number`, `position`, `monthly_salary`,
`bank_name`, `bank_account`, `employment_date`.
Casual-only: `daily_rate`, `assigned_event` (FK → Event).
Type-specific requirements are enforced at the serializer layer.

### employees_allowance
FK → Employee. `name`, `amount`, `taxable` (bool). Recurring earnings for permanent staff.

### attendance_attendance
FK → Employee, optional FK → Event. `date`, `status` (`present|absent|half_day`),
`approved`, `overtime_hours`, `notes`. `unique_together(employee, date)`. A
`day_fraction` property maps present→1.0, half_day→0.5, absent→0 for casual pay.

### payroll_statutoryconfig
The editable rate book: `name`, `effective_date`, `active`, `personal_relief`,
`nssf_rate`, `nssf_lower_limit`, `nssf_upper_limit`, `shif_rate`, `shif_minimum`,
`housing_levy_rate`, `overtime_multiplier`, `monthly_hours`,
`apply_statutory_to_casuals`. Saving a config as active deactivates the others; exactly
one is active at a time.

### payroll_payeband
FK → StatutoryConfig. `order`, `lower_bound`, `upper_bound` (nullable = ∞), `rate`.
Progressive monthly PAYE bands.

### payroll_payrollperiod
`year`, `month` (`unique_together`), `status` (`draft|processed|finalized`),
`config` (FK snapshot of the StatutoryConfig used), `processed_at`, `notes`.

### payroll_otherdeduction
FK → Employee, optional FK → PayrollPeriod. `name`, `amount`. Ad-hoc deductions
(advances, loans, etc.).

### payroll_payslip  (immutable snapshot)
FK → PayrollPeriod, FK → Employee (`unique_together`). Stores `days_worked`,
`basic_salary`, `allowances`, `overtime`, `gross_pay`, `paye`, `nssf`, `shif`,
`housing_levy`, `other_deductions`, `total_deductions`, `net_pay`, a JSON `breakdown`
trace, and the generated `pdf` file. Once written it is never recomputed in place.

### core_auditlog  (append-only)
`actor` (FK → User), `action` (login, employee CRUD, payroll_run, payroll_finalize,
payslip, export…), `target`, JSON `detail`, `ip_address`, `created_at`.

## 6. Entity Relationship Diagram

```
        User (admin)
          │ actor
          ▼
       AuditLog

  Event 1───* Employee 1───* Allowance
                  │  1
                  ├───────────* Attendance *───────────1 Event
                  │  1
                  ├───────────* OtherDeduction *────────0..1 PayrollPeriod
                  │  1                                          │ 1
                  └───────────* Payslip *────────────────────── ┘
                                                          
  StatutoryConfig 1───* PayeBand
  StatutoryConfig 1───* PayrollPeriod   (config snapshot per period)
  PayrollPeriod   1───* Payslip
```

Cardinality summary:
- An **Employee** has many **Allowances**, **Attendance** records, **OtherDeductions**, and **Payslips**.
- An **Event** has many **Employees** (assignment) and many **Attendance** records.
- A **StatutoryConfig** has many **PayeBands** and is referenced by many **PayrollPeriods**.
- A **PayrollPeriod** has many **Payslips** (one per paid employee; `unique(period, employee)`).
- A **User** (administrator) authors many **AuditLog** entries.

## 7. API surface (all under `/api/v1/`, administrator-only)

```
POST   auth/login/                 → { access, refresh, user }
POST   auth/refresh/               → { access }
POST   auth/logout/                blacklist refresh
GET    auth/me/                    current user
POST   auth/change-password/

GET/POST/PATCH/DELETE  employees/         + filters (employee_type, search, status)
POST/DELETE            allowances/
GET                    events/

GET/POST/DELETE        attendance/         + filters (date, month, year)
POST                   attendance/bulk/    mark many employees on one date

GET/POST               payroll-periods/
POST                   payroll-periods/{id}/run/
POST                   payroll-periods/{id}/finalize/
GET                    payslips/           + ?period=
GET                    payslips/{id}/pdf/  inline PDF
GET/PATCH              statutory-config/   + statutory-config/active/
PATCH                  paye-bands/{id}/
GET/POST               other-deductions/

GET    dashboard/
GET    reports/monthly-payroll/    + ?format=csv
GET    reports/casual-workers/     + ?format=csv
GET    reports/statutory/          + ?format=csv
GET    audit-logs/                 read-only
```

## 8. Security

JWT authentication (60-min access, 7-day refresh, refresh blacklisting on logout);
Django password hashing; `IsAdministrator` as the global default permission; CORS
restricted to the configured frontend origin; audit logging of all sensitive actions;
and production hardening (secure cookies, HSTS, `SECURE_SSL_REDIRECT`, etc.) switched on
automatically when `DEBUG=False`.

## 9. Scalability notes

Stateless JWT API scales horizontally behind a load balancer; PostgreSQL handles growth
well beyond the initial <10 employees; the payroll run is transactional and batched;
indexes exist on the natural lookups (`employee_number`, `national_id`,
`unique(employee, date)`, `unique(year, month)`). Future enhancements (email/SMS payslip
delivery, leave management, an employee self-service portal, multi-company) map cleanly
onto the existing app/service boundaries.
