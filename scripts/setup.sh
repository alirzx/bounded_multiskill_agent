#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
command -v uv >/dev/null || { echo "Install uv first (https://docs.astral.sh/uv/)." >&2; exit 2; }
extras=(--extra dev)
if [[ "${1:-}" == "--api" ]]; then extras+=(--extra api); fi
uv sync --locked "${extras[@]}"
if [[ ! -e .env ]]; then
  (umask 077; cp .env.example .env)
  echo "Created .env; fill in your authorized free-tier key before live use."
fi
