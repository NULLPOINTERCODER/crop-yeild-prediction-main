#!/bin/bash
# Exit on any error
set -e

echo "--- Installing Dependencies ---"
# Using --break-system-packages because Vercel's build environment is externally managed (PEP 668)
python3 -m pip install -r requirements.txt --break-system-packages --no-cache-dir

echo "--- Running Migrations ---"
# Prefer direct (unpooled) connection for schema migrations when available (e.g. Neon)
if [ -n "$DATABASE_URL_UNPOOLED" ]; then
  DATABASE_URL="$DATABASE_URL_UNPOOLED" python3 manage.py migrate --noinput
else
  python3 manage.py migrate --noinput
fi

echo "--- Collecting Static Files ---"
python3 manage.py collectstatic --noinput --clear

echo "--- Build Finished ---"
