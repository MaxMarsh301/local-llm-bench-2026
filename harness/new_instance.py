#!/usr/bin/env python3
"""Prepare a fresh, clean test DSH home/workspace for one model (does not start it).

Usage: new_instance.py <slug> <model-id> [--force]
"""
import os
import shutil
import sys

ROOT = '/home/anton/projects/anton/anton-llm'
BENCH = f'{ROOT}/research/local-llm-bench/model-bench-v2'
SAMPLE = 'qwen4-q8-bf16-test'
TEMPLATE = f'{BENCH}/overlay.template.yml'

slug = sys.argv[1]
model_id = sys.argv[2]
force = '--force' in sys.argv[3:]

home = f'{BENCH}/homes/{slug}'
workspace = f'{BENCH}/workspaces/{slug}'
if os.path.exists(home):
    if not force:
        raise SystemExit(f'home already exists, refusing to overwrite: {home}')
    if os.path.exists(f'{home}/sessions') or os.path.exists(f'{home}/storages'):
        raise SystemExit(f'refusing to delete a home with sessions/storages: {home}')
    shutil.rmtree(home)
if os.path.exists(workspace):
    if not force:
        raise SystemExit(f'workspace already exists, refusing to overwrite: {workspace}')
    shutil.rmtree(workspace)

os.makedirs(home, mode=0o700)
os.makedirs(workspace, mode=0o700)

# Fresh overlay: same clean local provider, default model switched for this test.
# deepseek-flash is not in the local service catalog: it is the built-in
# deepseek-official API route; the DSH launcher supplies DEEPSEEK_API_KEY.
src = open(TEMPLATE, encoding='utf-8').read()
if model_id == 'deepseek-flash':
    old = ('    provider: anton-local-bench\n'
           '    model: qwen4-35b-a3b-q8\n'
           '    contextWindow: 262144\n')
    new = ('    provider: deepseek-official\n'
           '    model: deepseek-flash\n'
           '    contextWindow: 262144\n')
    if src.count(old) != 1:
        raise SystemExit(f'unexpected default provider block count: {src.count(old)}')
    dst = src.replace(old, new)
else:
    old = '    model: qwen4-35b-a3b-q8\n'
    if src.count(old) != 1:
        raise SystemExit(f'unexpected default model lines in overlay: {src.count(old)}')
    dst = src.replace(old, f'    model: {model_id}\n')
with open(f'{home}/overlay.yml', 'w', encoding='utf-8') as f:
    f.write(dst)
if model_id == 'deepseek-flash':
    # The clean DSH mounts the credential store, so a launch-environment key
    # would be shadowed by an empty store. Seed the reference in the private
    # per-test store; never write it into the overlay/template.
    import yaml
    key = open('/home/anton/.secrets/.env_deepseek', encoding='utf-8').read().strip()
    cred_path = f'{home}/.credentials.yaml'
    with open(cred_path, 'w', encoding='utf-8') as f:
        yaml.safe_dump({'version': 1, 'refs': {'DEEPSEEK_API_KEY': key}, 'records': {}}, f, sort_keys=False)
    os.chmod(cred_path, 0o600)
# References are the only inputs in the test workspace.
shutil.copytree(f'{BENCH}/references', f'{workspace}/references')
print('prepared home:', home)
print('prepared workspace:', workspace)
print('default model:', model_id)
