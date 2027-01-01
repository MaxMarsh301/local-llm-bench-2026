#!/usr/bin/env bash
# NInfer-all launcher for the anton-llm service. The model card exposes only --api-key,
# so read the service's private backend key here instead of embedding it in the catalog.
set -euo pipefail
token_file=/home/anton/projects/anton/anton-llm/data/inference-key
token=$(tr -d '\r\n' < "$token_file")
exec /home/anton/ninfer/2026-12-17.4/ninfer-linux-x64-cuda13.4-sm75-80-86-89-120a-7bc7a20de293/ninfer-serve "$@" \
    --vision --default-reasoning-effort max --api-key "$token"
