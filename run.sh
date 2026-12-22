#!/usr/bin/env bash
set -euo pipefail
if [[ ! -d .venv ]]; then python3 -m venv .venv; fi
source .venv/bin/activate
if [[ ! -f .env ]]; then cp .env.example .env; echo "Created .env. Set AIRM0X_SECRET_KEY before using this beyond local testing."; fi
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
