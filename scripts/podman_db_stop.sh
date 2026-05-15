#!/usr/bin/env bash
set -euo pipefail

echo "Stopping AvantFAX development database..."
podman stop avantfax-db && podman rm avantfax-db
echo "Database stopped and removed"
