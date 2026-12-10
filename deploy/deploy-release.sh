#!/usr/bin/env bash
set -euo pipefail
sha=$1
cd "$2"
git diff --quiet && git diff --cached --quiet || { echo 'Hay cambios locales en el checkout de producción.' >&2; exit 1; }
git fetch "$3" HEAD
test "$(git rev-parse FETCH_HEAD)" = "$sha"
git checkout --detach "$sha"
docker compose --env-file .env.deploy config --quiet
docker compose --env-file .env.deploy up --build --wait --wait-timeout 180
docker compose --env-file .env.deploy exec -T api python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health/ready',timeout=5)"
