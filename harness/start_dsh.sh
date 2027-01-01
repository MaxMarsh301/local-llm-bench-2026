#!/usr/bin/env bash
# Start one clean test DSH unit and record its tokenized WebUI URL.
set -euo pipefail
slug="$1"
root=/home/anton/projects/anton/anton-llm
home="$root/research/local-llm-bench/model-bench-v2/homes/$slug"
[ -f "$home/overlay.yml" ] || { echo "missing overlay: $home/overlay.yml" >&2; exit 1; }
export XDG_RUNTIME_DIR=/run/user/1000
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus
unit="dsh-bench-test@${slug}.service"
if ss -ltn | grep -q ':3110 '; then
  echo "port 3110 is already in use; stop the previous test DSH first" >&2
  exit 1
fi
since=$(date +%s)
busctl --user call org.freedesktop.systemd1 /org/freedesktop/systemd1 org.freedesktop.systemd1.Manager StartUnit ss "$unit" replace >/dev/null
for i in $(seq 1 60); do
  url=$(journalctl --user -u "$unit" --since "@$since" -o cat --no-pager 2>/dev/null | grep -oE 'http://192\.168\.10\.120:3110/\?token=[A-Za-z0-9._-]+' | tail -1 || true)
  if [ -n "$url" ]; then
    printf '%s\n' "$url" > "$home/host-access.txt"
    chmod 600 "$home/host-access.txt"
    echo "URL: $url"
    sleep 1
    code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "$url" || true)
    echo "HTTP: $code"
    exit 0
  fi
  sleep 1
done
echo "no WebUI URL in journal yet; last lines:" >&2
journalctl --user -u "$unit" -n 30 --no-pager >&2 || true
exit 2
