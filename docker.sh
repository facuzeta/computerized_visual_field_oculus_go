#!/bin/sh
# Arranca el test con Docker en macOS o Linux. Apagar: ./docker.sh down
set -e
cd "$(dirname "$0")"
if [ -z "$VF_IP" ]; then
  if [ "$(uname)" = Darwin ]; then
    VF_IP=$(ipconfig getifaddr "$(route -n get default | awk '/interface:/ {print $2}')")
  else
    VF_IP=$(ip route get 192.0.2.1 | sed -n 's/.* src \([0-9.]*\).*/\1/p')
  fi
fi
[ -n "$VF_IP" ] || { echo "No encontré la IP / IP not found. Usá: VF_IP=192.168.x.x ./docker.sh" >&2; exit 1; }
VF_UID=$(id -u) VF_GID=$(id -g)
export VF_IP VF_UID VF_GID
if [ "$1" = down ]; then exec docker compose down; fi
mkdir -p resultados certs && chmod 700 certs
docker compose up -d --build
echo
echo "Monitor (esta computadora / this computer): http://localhost:${VF_MONITOR_PORT:-8080}"
echo "Visor / headset:                            https://$VF_IP:${VF_PORT:-8443}"
