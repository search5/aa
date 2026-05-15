#!/usr/bin/env bash
set -euo pipefail

echo "Starting AvantFAX development database..."
podman run -d \
  --name avantfax-db \
  -e POSTGRES_DB=avantfax \
  -e POSTGRES_USER=avantfax \
  -e POSTGRES_PASSWORD=avantfax_dev \
  -p 5432:5432 \
  postgres:17-alpine

echo "Database started on port 5432"
