# Super Kids Entertainers — Payroll Management System

A production-ready, web-based payroll system for managing permanent employees and
casual event workers, tracking attendance, processing monthly payroll with
**configurable Kenyan statutory deductions**, generating PDF payslips, and producing
reports. Administrator-only, secure, and built to scale from <10 employees upward.

**Stack:** Django 5 + Django REST Framework + PostgreSQL (backend) · React + Vite + Tailwind CSS (frontend)

---

## Repository layout

```
skps/
├── backend/      Django REST API (see ARCHITECTURE.md)
├── frontend/     React + Vite SPA
├── README.md     this file
├── ARCHITECTURE.md   system + clean-architecture design, schema, folder structure
└── DEPLOYMENT.md     step-by-step production deployment
```

---

## Quick start (local, SQLite — fastest path to a running demo)

### Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                    # then set USE_SQLITE=1 for the quick demo
python manage.py migrate
python manage.py seed_data        # creates admin + sample employees + a processed May 2026 payroll
python manage.py runserver
```

The API is now at `http://localhost:8000/api/v1/`.

### Frontend

```bash
cd frontend
npm install
cp .env.example .env              # VITE_API_BASE=/api/v1 (proxied to :8000 by Vite)
npm run dev
```

Open `http://localhost:5173`.

### Demo credentials

```
Username:  admin
Password:  Admin@12345
```

> For PostgreSQL (the production database) and full deployment, see **DEPLOYMENT.md**.

---

## What the seed data creates

- One administrator account (`admin` / `Admin@12345`).
- The **Kenya 2026** statutory configuration (PAYE bands, NSSF, SHIF, Housing Levy, personal relief) — all editable in **Settings**.
- Four permanent employees (a manager with allowances + three staff) and three casual workers.
- One event and a month of May 2026 attendance.
- A processed **May 2026** payroll period with seven payslips and generated PDFs.

---

## Payroll calculation (verified)

Statutory deductions follow current Kenyan law (as of June 2026) and are applied in the
correct order: **NSSF, SHIF and the Housing Levy are deducted from gross pay *before*
PAYE is computed** (they are allowable deductions that reduce taxable income).

Worked example — manager *Brian Otieno* (basic 120,000 + allowances 30,000 + overtime 1,600):

| Item | Amount (KES) |
|------|-------------:|
| Gross pay | 151,600.00 |
| NSSF (6%, capped at upper limit) | 6,480.00 |
| SHIF (2.75% of gross) | 4,169.00 |
| Housing Levy (1.5% of gross) | 2,274.00 |
| Taxable pay | 138,677.00 |
| PAYE (progressive bands − 2,400 personal relief) | 33,986.45 |
| **Net pay** | **104,690.55** |

The calculation engine stores **no government figures in code** — only arithmetic.
Every rate lives in the editable `StatutoryConfig`, and each payroll run snapshots the
active configuration so historical payslips never change when rates are later updated.

Casual workers are paid `daily_rate × approved days worked` and (by default) are not
subject to statutory deductions — this is a single configurable flag.

---

## Core features

- **Authentication** — JWT-based secure login, hashed passwords, administrator-only access.
- **Employees** — unified management of permanent staff and casual workers, with allowances.
- **Attendance** — fast bulk daily marking (present / half day / absent) with overtime and event assignment.
- **Payroll** — create periods, run/re-run, then finalize to lock; full payroll history.
- **Statutory deductions** — fully configurable PAYE bands, NSSF, SHIF, Housing Levy, reliefs.
- **PDF payslips** — generated per employee, stored, and re-downloadable.
- **Reports** — Monthly Payroll, Casual Worker, and Statutory Deduction reports, each exportable to CSV.
- **Audit logs** — append-only trail of logins, payroll runs, finalizations and exports.
- **Dashboard** — headcount, current/upcoming period, and recent activity.

See **ARCHITECTURE.md** for the database schema, ERD description, API surface, and the
clean-architecture rationale.
