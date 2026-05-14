#!/usr/bin/env bash
set -euo pipefail

echo "Stopping AvantFAX databases..."
podman stop avantfax-db avantfax-test-db 2>/dev/null || true
podman rm   avantfax-db avantfax-test-db 2>/dev/null || true
echo "Done."
