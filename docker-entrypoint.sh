#!/bin/sh
# AI-assisted: written by Claude (Anthropic) at Daniel Cronin's direction and reviewed by him.
# Container start-up: create the tables on a fresh volume (never wipes an existing
# database), optionally add the demo dogs, then hand the process over to gunicorn.
set -e

if [ -z "$FLASK_SECRET_KEY" ]; then
    echo "WARNING: FLASK_SECRET_KEY is not set; sessions are signed with the insecure default 'dev'." >&2
fi

flask --app app ensure-db

if [ "${PAWLINK_SEED_DEMO:-0}" = "1" ]; then
    flask --app app seed-demo
fi

exec gunicorn --bind 0.0.0.0:8000 --workers 2 --access-logfile - "app:create_app()"
