#!/usr/bin/env bash
set -euo pipefail
slug="$1"
port="${2:-3110}"
root=/home/anton/projects/anton/anton-llm
home="$root/research/local-llm-bench/model-bench-v2/homes/$slug"
[ -f "$home/overlay.yml" ] || { echo "missing overlay: $home/overlay.yml" >&2; exit 1; }
# Proxy for DSH and every tool it spawns (web_fetch, bash/curl, git, etc.).
# The file is private (0600) because the URL carries proxy credentials.
# DeepSeek API credential for the remote comparison model. Read from the
# private secret file; never copy it into an overlay or log it.
if [ -f /home/anton/.secrets/.env_deepseek ]; then
  DEEPSEEK_API_KEY="$(cat /home/anton/.secrets/.env_deepseek)"
  export DEEPSEEK_API_KEY
fi
proxy_env="$root/runtimes/dsh-bench-test.env"
if [ -f "$proxy_env" ]; then
  set -a
  . "$proxy_env"
  set +a
fi

# Headless Chrome runs CfT behind a local auth-forwarding proxy: Google Chrome
# on this host has a managed PAC policy and ignores --proxy-server; CfT honors it.
export DSH_BENCH_PROXY=1
export DSH_BENCH_WORKSPACE="$root/research/local-llm-bench/model-bench-v2/workspaces/$slug"
export PATH="$root/research/local-llm-bench/model-bench-v2/bin:$PATH"
proxy_port=41000
if ! (echo >/dev/tcp/127.0.0.1/$proxy_port) >/dev/null 2>&1; then
  nohup python3 "$root/research/local-llm-bench/model-bench-v2/local_auth_proxy.py" "$proxy_port" >/dev/null 2>&1 &
  for i in $(seq 1 25); do
    if (echo >/dev/tcp/127.0.0.1/$proxy_port) >/dev/null 2>&1; then break; fi
    sleep 0.2
  done
fi
if ! (echo >/dev/tcp/127.0.0.1/$proxy_port) >/dev/null 2>&1; then
  echo "local auth proxy did not start on 127.0.0.1:$proxy_port" >&2
  exit 1
fi

# Per-test temperature/memory telemetry. It lives in the unit's cgroup, so
# stopping the test DSH stops the sampler as well.
nohup python3 "$root/research/local-llm-bench/model-bench-v2/telemetry_logger.py" "$slug" 5 >/dev/null 2>&1 &

cd "$root"
exec env DSH_HOME="$home" node /home/anton/projects/anton/anton-llm/runtimes/dsh-npm-0.3.0-rc.4/node_modules/@deepseek-ai/dsh/lib/bin.js \
  --profile web --patch "$home/overlay.yml" --host 192.168.10.120 --port "$port" --no-open
