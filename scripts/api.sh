#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
[[ -x .venv/bin/python ]] || { echo "Run scripts/setup.sh --api first." >&2; exit 2; }
# API_ENABLED must be explicitly true in environment or .env.
exec .venv/bin/python -m multi_skill_agent.api
