#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
python3 Scripts/configure.py
python3 Scripts/assets.py
docker compose up --build -d --wait
port=$(sed -n 's/^WEB_PORT=//p' .env)
for i in $(seq 1 40); do
  if curl -fsS "http://127.0.0.1:$port/api/me" >/dev/null 2>&1; then
    echo "http://127.0.0.1:$port • Yönetici: admin@radar.test • Şifre .env dosyasında (ADMIN_PASSWORD)"
    exit 0
  fi
  sleep 1
done
docker compose logs --tail=20 web
exit 1
