#!/usr/bin/env bash
# Render build script for the SKPS Django backend.
# Render runs this once per deploy, before starting the web service.
set -o errexit

pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate

# Seed demo data only once (admin user + sample employees + a processed payroll).
# Safe to re-run: the command is a no-op if the admin user already exists.
if [ "${SEED_DEMO_DATA:-false}" = "true" ]; then
  python manage.py seed_data || true
fi
