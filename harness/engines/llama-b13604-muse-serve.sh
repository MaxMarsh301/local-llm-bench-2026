#!/usr/bin/env bash
# llama.cpp b13604 + CUDA 12.8 runtime for Muse Glimmer 1.5 vision/DFlash packs.
set -euo pipefail
CUDA=/srv/llm/models/llama-b13604/cudart-llama-b13604-bin-ubuntu-cuda-12.8-x64
BIN=/srv/llm/models/llama-b13604/llama-b13604
export LD_LIBRARY_PATH="$CUDA:$BIN${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
exec "$BIN/llama-server" --reasoning-effort xhigh "$@"
