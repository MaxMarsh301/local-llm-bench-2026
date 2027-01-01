#!/usr/bin/env bash
# Stop one clean test DSH unit and wait until port 3110 is released.
set -euo pipefail
slug="$1"
export XDG_RUNTIME_DIR=/run/user/1000
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus
unit="dsh-bench-test@${slug}.service"
busctl --user call org.freedesktop.systemd1 /org/freedesktop/systemd1 org.freedesktop.systemd1.Manager StopUnit ss "$unit" replace >/dev/null
for i in $(seq 1 30); do
  if ! ss -ltn | grep -q ':3110 '; then
    echo "stopped: $unit; port 3110 free"
    exit 0
  fi
  sleep 1
done
echo "port 3110 still in use after stop: $unit" >&2
exit 1
