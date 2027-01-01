#!/usr/bin/env python3
"""Drive one isolated test DSH session: create standard session, send prompt, wait, save artifacts.

Usage:
  drive.py <slug> create
  drive.py <slug> prompt
  drive.py <slug> wait [max_wait_seconds]
  drive.py <slug> state
  drive.py <slug> watch [max_wait_seconds]   # create+prompt+wait not used; run steps separately
"""
import datetime
import http.cookiejar
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid

ROOT = '/home/anton/projects/anton/anton-llm'
BENCH = f'{ROOT}/research/local-llm-bench/model-bench-v2'


def now_ms():
    return int(time.time() * 1000)


def now_iso():
    return datetime.datetime.now().astimezone().isoformat(timespec='seconds')


class Client:
    def __init__(self, slug):
        self.slug = slug
        self.home = f'{BENCH}/homes/{slug}'
        self.workspace = f'{BENCH}/workspaces/{slug}'
        self.outdir = f'{BENCH}/results/{slug}'
        os.makedirs(self.outdir, exist_ok=True)
        self.url = open(f'{self.home}/host-access.txt', encoding='utf-8').read().strip()
        from urllib.parse import urlparse, parse_qs
        parsed = urlparse(self.url)
        self.base = f'{parsed.scheme}://{parsed.netloc}/'
        self.token = parse_qs(parsed.query).get('token', [''])[0]
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.opener.open(self.url, timeout=30).read()

    def call(self, path, args, timeout=180):
        body = json.dumps({
            'type': 'client-request',
            'rpcId': 'bench-' + uuid.uuid4().hex[:12],
            'method': path,
            'payload': {'args': args},
        }).encode()
        req = urllib.request.Request(
            f'{self.base}api/{path}', data=body, method='POST',
            headers={'Content-Type': 'application/json', 'Origin': self.base.rstrip('/')},
        )
        with self.opener.open(req, timeout=timeout) as resp:
            return json.load(resp)

    def sid_file(self):
        return f'{self.outdir}/session-id.txt'

    def get_sid(self):
        return open(self.sid_file(), encoding='utf-8').read().strip()

    def save_json(self, name, obj):
        with open(f'{self.outdir}/{name}', 'w', encoding='utf-8') as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
            f.write('\n')


def cmd_create(c):
    result = c.call('session/create', {'request': {
        'cwd': c.workspace,
        'agentPreset': 'standard',
    }})
    c.save_json('session-create.json', result)
    ok = result.get('result', {}).get('ok')
    print('create:', json.dumps(result, ensure_ascii=False)[:600], flush=True)
    if not ok:
        raise SystemExit('session/create failed')
    sid = result['result']['value']['sessionId']
    with open(c.sid_file(), 'w', encoding='utf-8') as f:
        f.write(sid + '\n')
    preset = result['result']['value'].get('agentPreset')
    print('sessionId:', sid, 'agentPreset:', preset, flush=True)
    if preset != 'standard':
        raise SystemExit(f'expected standard preset, got {preset!r}')


def cmd_prompt(c):
    sid = c.get_sid()
    prompt = open(f'{BENCH}/prompt.md', encoding='utf-8').read()
    start_ms = now_ms()
    with open(f'{c.outdir}/start-ms.txt', 'w') as f:
        f.write(str(start_ms) + '\n')
    with open(f'{c.outdir}/start-iso.txt', 'w') as f:
        f.write(now_iso() + '\n')
    result = c.call('session/prompt', {'request': {
        'requestId': str(uuid.uuid4()),
        'sessionId': sid,
        'mode': 'queue',
        'content': [{'type': 'text', 'text': prompt}],
        'clientTimeZone': 'Europe/Moscow',
    }})
    c.save_json('prompt-response.json', result)
    print('prompt:', json.dumps(result, ensure_ascii=False)[:800], flush=True)
    if not result.get('result', {}).get('ok'):
        raise SystemExit('session/prompt failed')


def cmd_state(c):
    out = c.call('session/state', {'request': {'sessionId': c.get_sid()}})
    c.save_json('state.json', out)
    print(json.dumps(out, ensure_ascii=False), flush=True)
    return out


def cmd_wait(c, max_wait=14400):
    sid = c.get_sid()
    start = time.time()
    seen_running = False
    last = None
    state = None
    while time.time() - start < max_wait:
        out = c.call('session/state', {'request': {'sessionId': sid}})
        if not out.get('result', {}).get('ok'):
            print('state error:', json.dumps(out, ensure_ascii=False)[:500], flush=True)
            time.sleep(5)
            continue
        state = out['result']['value']
        brief = (state.get('active'), state.get('running'),
                 [x.get('placement') for x in (state.get('queue') or [])],
                 state.get('pendingInput'), state.get('cursor'))
        if brief != last:
            print(time.strftime('%H:%M:%S'), brief, flush=True)
            last = brief
        if state.get('running'):
            seen_running = True
        elif seen_running:
            break
        if state.get('pendingInput'):
            print('pending input; stopping watch', state.get('pendingInput'), flush=True)
            break
        time.sleep(5)
    else:
        print('timeout waiting for turn end', flush=True)
        raise SystemExit(3)
    end_ms = now_ms()
    with open(f'{c.outdir}/end-ms.txt', 'w') as f:
        f.write(str(end_ms) + '\n')
    with open(f'{c.outdir}/end-iso.txt', 'w') as f:
        f.write(now_iso() + '\n')
    c.save_json('final-state.json', state)
    start_ms = int(open(f'{c.outdir}/start-ms.txt').read().strip())
    print('turn_end', now_iso(), 'wall_s', round((end_ms - start_ms) / 1000, 3), flush=True)
    if state is not None and state.get('pendingInput'):
        raise SystemExit(4)


def main():
    slug, action = sys.argv[1], sys.argv[2]
    c = Client(slug)
    if action == 'create':
        cmd_create(c)
    elif action == 'prompt':
        cmd_prompt(c)
    elif action == 'state':
        cmd_state(c)
    elif action == 'wait':
        cmd_wait(c, int(sys.argv[3]) if len(sys.argv) > 3 else 14400)
    else:
        raise SystemExit(f'unknown action {action}')


if __name__ == '__main__':
    main()
