#!/bin/bash
# Testomgeving starten of stoppen / Start or stop the test environment
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
export PATH="/usr/local/bin:/opt/homebrew/bin:$HOME/.orbstack/bin:$PATH"
command -v orb >/dev/null || { echo "Installeer OrbStack / Install OrbStack https://orbstack.dev"; exit 1; }
docker --context orbstack info >/dev/null 2>&1 || orb start
docker --context orbstack info >/dev/null
mkdir -p .test/{photos,data,output}
if [ ! -s .test/password ]; then openssl rand -hex 16 > .test/password; fi
export TEST_PASSWORD="$(cat .test/password)"
compose() { docker --context orbstack compose --env-file /dev/null -p frame-moments-test -f compose.test.yaml "$@"; }
case "${1:-start}" in
  stop) compose down; exit ;;
  logs) compose logs --tail 60; exit ;;
  start) ;;
  *) echo "Gebruik / Usage: bash Mac/Test.command [start|stop|logs]"; exit 2 ;;
esac
compose config --quiet
compose build
compose run --rm --no-deps -T -v "$PWD/.test/photos:/demo" gallery python - < demo.py
compose up -d --wait --wait-timeout 120
compose exec -T gallery python - < check.py
echo "Testomgeving / Test environment  http://127.0.0.1:8788"
echo "Gebruiker / User  frame"
echo "Testwachtwoord / Test password  $TEST_PASSWORD"
open http://127.0.0.1:8788
