# Deployment Guide

This guide has two paths:

- **A — Cloud deploy on Render + Vercel (no domain required).** Fastest way to get a
  shareable demo link. Free tier. Start here for client demos.
- **B — Self-hosted on an Ubuntu server** with PostgreSQL, Gunicorn and Nginx. For a
  permanent production install on your own infrastructure.

A local development setup is in the main README.

---

# Path A — Render (backend + database) + Vercel (frontend)

No domain needed: Render gives the API a `*.onrender.com` URL and Vercel gives the SPA a
`*.vercel.app` URL. The repo already contains `render.yaml` (backend blueprint) and
`frontend/vercel.json` (SPA routing).

> Free-tier caveats to know before a demo: Render free web services **sleep after ~15
> minutes of inactivity** — the first request then takes ~30–50s to wake (open the link a
> minute before showing the client). The free Render Postgres database **expires ~30 days
> after creation**, and the instance filesystem is ephemeral, so generated payslip PDFs
> are regenerated whenever payroll is re-run. All fine for a demo; not for long-term
> production (use Path B or a paid tier for that).

### A1. Push the project to GitHub

```bash
cd skps
git init && git add . && git commit -m "Payroll system"
git branch -M main
git remote add origin https://github.com/<you>/skps.git
git push -u origin main
```

### A2. Deploy the backend (Render Blueprint)

1. Render Dashboard → **New + → Blueprint** → connect the repo. Render reads `render.yaml`
   and provisions the `skps-db` Postgres database and the `skps-backend` web service.
2. `SECRET_KEY` is generated automatically and `DATABASE_URL` is wired from the database.
   Leave `FRONTEND_ORIGIN` blank for now (filled in step A4).
3. Click **Apply**. The build runs `build.sh` (install → collectstatic → migrate →
   seed demo data). When live, note the URL, e.g. `https://skps-backend.onrender.com`.
4. Verify: open `https://skps-backend.onrender.com/api/v1/dashboard/` — a `401`
   (auth required) means the API is up.

### A3. Deploy the frontend (Vercel)

1. Vercel → **Add New → Project** → import the same repo.
2. Set **Root Directory** to `frontend` (Vercel auto-detects Vite + the `dist` output).
3. Add an environment variable:
   `VITE_API_BASE = https://skps-backend.onrender.com/api/v1`
4. **Deploy.** Note the URL, e.g. `https://skps.vercel.app`.

### A4. Connect the two (CORS)

1. In Render → `skps-backend` → **Environment**, set
   `FRONTEND_ORIGIN = https://skps.vercel.app` and save (the service redeploys).
2. Open the Vercel URL and log in with `admin` / `Admin@12345`.
3. **Change the admin password immediately** (Settings → Change Password), then set
   `SEED_DEMO_DATA=false` in Render so future deploys don't reseed.

That's the whole demo. To later attach a real domain, add it in each dashboard (Render
custom domain for the API, Vercel domain for the SPA) and update `FRONTEND_ORIGIN` /
`VITE_API_BASE` accordingly — no code changes.

---

# Path B — Self-hosted (Ubuntu + PostgreSQL + Gunicorn + Nginx)

## 0. Prerequisites

- Ubuntu 22.04+ (or similar), Python 3.11+, Node.js 18+, PostgreSQL 14+, Nginx.
- A domain (e.g. `payroll.superkids.co.ke`) pointed at the server, and (recommended)
  a TLS certificate via Let's Encrypt / Certbot.

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip postgresql nginx
# Node via NodeSource if not present
```

---

## 1. PostgreSQL

```bash
sudo -u postgres psql <<'SQL'
CREATE DATABASE skps;
CREATE USER skps WITH PASSWORD 'choose-a-strong-password';
ALTER ROLE skps SET client_encoding TO 'utf8';
ALTER ROLE skps SET timezone TO 'Africa/Nairobi';
GRANT ALL PRIVILEGES ON DATABASE skps TO skps;
SQL
```

On PostgreSQL 15+ also grant schema privileges:

```bash
sudo -u postgres psql -d skps -c "GRANT ALL ON SCHEMA public TO skps;"
```

---

## 2. Backend

```bash
cd /opt
sudo git clone <your-repo> skps   # or copy the project here
cd /opt/skps/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `/opt/skps/backend/.env` (do **not** keep `USE_SQLITE`):

```ini
SECRET_KEY=<a-long-random-string>          # python -c "import secrets;print(secrets.token_urlsafe(64))"
DEBUG=False
ALLOWED_HOSTS=payroll.superkids.co.ke
DB_NAME=skps
DB_USER=skps
DB_PASSWORD=choose-a-strong-password
DB_HOST=localhost
DB_PORT=5432
FRONTEND_ORIGIN=https://payroll.superkids.co.ke
COMPANY_NAME=Super Kids Entertainers
COMPANY_ADDRESS=Nairobi, Kenya
COMPANY_EMAIL=admin@superkids.co.ke
```

Migrate, collect static, and create the first admin:

```bash
python manage.py migrate
python manage.py collectstatic --noinput

# Option A — seed sample data (includes admin / Admin@12345 — CHANGE THE PASSWORD AFTER LOGIN)
python manage.py seed_data

# Option B — production: create only the statutory config + your own superuser
python manage.py createsuperuser
# then log in and configure rates under Settings, or run seed_data and delete the samples
```

> Setting `DEBUG=False` automatically enables security hardening (secure cookies, HSTS,
> SSL redirect). Make sure TLS is terminated (Nginx + Certbot) before going live, or the
> SSL redirect will loop.

### Run with Gunicorn (systemd)

`/etc/systemd/system/skps.service`:

```ini
[Unit]
Description=SKPS Gunicorn
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/opt/skps/backend
EnvironmentFile=/opt/skps/backend/.env
ExecStart=/opt/skps/backend/.venv/bin/gunicorn config.wsgi:application \
  --bind 127.0.0.1:8000 --workers 3 --timeout 60

[Install]
WantedBy=multi-user.target
```

```bash
sudo chown -R www-data:www-data /opt/skps/backend/media /opt/skps/backend/staticfiles
sudo systemctl daemon-reload
sudo systemctl enable --now skps
```

---

## 3. Frontend

Build the SPA against the production API path:

```bash
cd /opt/skps/frontend
npm ci            # or: npm install
echo "VITE_API_BASE=/api/v1" > .env
npm run build     # outputs static files to dist/
```

Serve `dist/` directly from Nginx (no Node process needed in production).

---

## 4. Nginx

`/etc/nginx/sites-available/skps`:

```nginx
server {
    listen 80;
    server_name payroll.superkids.co.ke;

    # React SPA
    root /opt/skps/frontend/dist;
    index index.html;

    location / {
        try_files $uri /index.html;
    }

    # API → Gunicorn
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Django admin (optional)
    location /admin/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Collected static + generated payslip PDFs
    location /static/ { alias /opt/skps/backend/staticfiles/; }
    location /media/  { alias /opt/skps/backend/media/; }

    client_max_body_size 10M;
}
```

```bash
sudo ln -s /etc/nginx/sites-available/skps /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx

# TLS
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d payroll.superkids.co.ke
```

---

## 5. Post-deploy checklist

- [ ] Log in and **change the admin password** immediately (Settings → Change Password).
- [ ] Review and confirm statutory rates under **Settings** (they are correct as of June 2026, but verify against the latest KRA / NSSF / SHA guidance).
- [ ] If you ran `seed_data` on production, delete the sample employees you don't need.
- [ ] Confirm a payslip PDF downloads correctly (validates `media/` permissions).
- [ ] Set up database backups (see below).

---

## 6. Data backup

```bash
# Nightly logical backup (add to cron)
pg_dump -U skps -h localhost skps | gzip > /var/backups/skps-$(date +%F).sql.gz

# Restore
gunzip -c /var/backups/skps-YYYY-MM-DD.sql.gz | psql -U skps -h localhost skps
```

Also back up `/opt/skps/backend/media/` (stored payslip PDFs).

---

## 7. Updating the deployment

```bash
cd /opt/skps && git pull
cd backend && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
sudo systemctl restart skps
cd ../frontend && npm ci && npm run build
sudo systemctl reload nginx
```

---

## Alternative: Docker / platform hosting

The same backend runs unchanged on any platform that provides PostgreSQL and a WSGI
runtime (Render, Railway, Fly.io, a VPS, etc.): set the environment variables from
section 2, run `migrate` + `collectstatic`, and start `gunicorn config.wsgi`. The
frontend `dist/` is static and can be hosted on the same Nginx, a CDN, or any static
host, with `VITE_API_BASE` pointed at the API origin.
