#!/usr/bin/env bash
set -euo pipefail

echo "Starting AvantFAX dev databases..."

podman run -d \
  --name avantfax-db \
  -e POSTGRES_DB=avantfax \
  -e POSTGRES_USER=avantfax \
  -e POSTGRES_PASSWORD=avantfax_dev \
  -p 5432:5432 \
  postgres:17-alpine

podman run -d \
  --name avantfax-test-db \
  -e POSTGRES_DB=avantfax_test \
  -e POSTGRES_USER=avantfax \
  -e POSTGRES_PASSWORD=avantfax_test \
  -p 5433:5432 \
  postgres:17-alpine

echo "Waiting for databases to be ready..."
sleep 3

echo "Done. Containers: avantfax-db (5432), avantfax-test-db (5433)"
