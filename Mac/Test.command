#!/bin/bash
# Testomgeving starten of stoppen / Start or stop the test environment
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
export PATH="/usr/local/bin:/opt/homebrew/bin:$HOME/.orbstack/bin:$PATH"
command -v orb >/dev/null || { echo "Installeer OrbStack / Install OrbStack https://orbstack.dev"; exit 1; }
command -v docker >/dev/null || { echo "Open OrbStack en activeer Docker / Open OrbStack and enable Docker"; exit 1; }
if ! docker --context orbstack info >/dev/null 2>&1; then
  echo "OrbStack starten… / Starting OrbStack…"
  open -a OrbStack
  for attempt in {1..30}; do
    docker --context orbstack info >/dev/null 2>&1 && break
    sleep 2
  done
  docker --context orbstack info >/dev/null || {
    echo "Controleer Docker in OrbStack / Check Docker in OrbStack"
    exit 1
  }
fi
export TEST_UID="$(id -u)" TEST_GID="$(id -g)"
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
echo "Testomgeving bouwen… / Building test environment…"
compose config --quiet
compose build
compose run --rm --no-deps -T -v "$PWD/.test/photos:/demo" gallery python - < demo.py
compose up -d --wait --wait-timeout 120
compose exec -T gallery python - < check.py
echo "Testomgeving / Test environment  http://127.0.0.1:8789"
echo "Gebruiker / User  frame"
echo "Testwachtwoord / Test password  $TEST_PASSWORD"
open http://127.0.0.1:8789
