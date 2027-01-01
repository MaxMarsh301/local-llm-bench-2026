#!/usr/bin/env python3
"""Record model-service memory/GPU snapshot plus recent load operations for one bench test."""
import datetime
import json
import os
import sqlite3
import sys
import urllib.request

ROOT = '/home/anton/projects/anton/anton-llm'
BENCH = f'{ROOT}/research/local-llm-bench/model-bench-v2'
CG = '/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/app.slice/qwen-stage1-inference.service'
TOKEN = open(f'{ROOT}/data/widget-key').read().strip()


def main():
    slug = sys.argv[1]
    label = sys.argv[2] if len(sys.argv) > 2 else 'snapshot'
    outdir = f'{BENCH}/results/{slug}'
    os.makedirs(outdir, exist_ok=True)
    req = urllib.request.Request('http://127.0.0.1:3391/status',
                                 headers={'Authorization': 'Bearer ' + TOKEN})
    status = json.load(urllib.request.urlopen(req, timeout=15))
    meminfo = {}
    for line in open('/proc/meminfo'):
        k, v = line.split(':', 1)
        meminfo[k] = v.strip()
    cg = {}
    for f in ('memory.current', 'memory.peak', 'memory.max', 'memory.high'):
        try:
            cg[f] = int(open(f'{CG}/{f}').read().strip())
        except Exception as e:
            cg[f] = str(e)
    con = sqlite3.connect(f'file:{ROOT}/data/state.sqlite3?mode=ro', uri=True)
    con.row_factory = sqlite3.Row
    ops = []
    for r in con.execute('select id,action,status,started_at,ended_at,error from operations order by started_at desc limit 12'):
        ops.append({
            'id': r['id'], 'action': r['action'], 'status': r['status'],
            'started_at': r['started_at'], 'ended_at': r['ended_at'],
            'duration_seconds': round((r['ended_at'] - r['started_at']) / 1000, 3) if r['ended_at'] else None,
            'error': r['error'],
        })
    con.close()
    snap = {
        'timestamp': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
        'status': {k: status.get(k) for k in ('phase', 'activeRequests', 'currentModel', 'lastError',
                                              'model', 'gpu', 'unit')},
        'cgroup': cg,
        'meminfo_kib': {k: meminfo.get(k) for k in ('MemTotal', 'MemAvailable', 'MemFree', 'SwapTotal', 'SwapFree')},
        'recent_operations': ops,
    }
    path = f'{outdir}/memory-{label}.json'
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(snap, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print('wrote', path)
    print(json.dumps({k: snap[k] for k in ('timestamp', 'cgroup', 'meminfo_kib')}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
