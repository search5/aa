#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
uv run python -m avantfax.cli.create_thumbnails "$@"
