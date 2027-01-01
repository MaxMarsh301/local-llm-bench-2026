#!/usr/bin/env python3
"""Periodic temperature/memory telemetry for one benchmark test.

Writes JSON Lines to research/local-llm-bench/model-bench-v2/results/<slug>/telemetry.jsonl.
Sources:
  CPU  - hwmon coretemp (Package id / per-core temps)
  RAM  - hwmon spd5118 DIMM temperature sensors (+ /proc/meminfo)
  GPU  - anton-llm widget /status (nvidia-smi data), with nvidia-smi fallback
  RAM usage - host /proc/meminfo and qwen-stage1-inference cgroup
"""
import datetime
import glob
import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = '/home/anton/projects/anton/anton-llm'
BENCH = f'{ROOT}/research/local-llm-bench/model-bench-v2'
CG = '/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/app.slice/qwen-stage1-inference.service'
WIDGET_TOKEN = f'{ROOT}/data/widget-key'
GIB = 1024 ** 3


def iso_now():
    return datetime.datetime.now().astimezone().isoformat(timespec='seconds')


def read_num(path):
    try:
        return int(open(path).read().strip())
    except Exception:
        return None


def hwmon_samples():
    cpu = {}
    dimms = {}
    for d in sorted(glob.glob('/sys/class/hwmon/hwmon*')):
        try:
            name = open(f'{d}/name').read().strip()
        except Exception:
            continue
        if name == 'coretemp':
            for f in sorted(glob.glob(f'{d}/temp*_input')):
                base = f[:-len('_input')]
                try:
                    v = int(open(f).read().strip()) / 1000.0
                except Exception:
                    continue
                try:
                    label = open(f'{base}_label').read().strip()
                except Exception:
                    label = os.path.basename(base)
                cpu[label] = round(v, 1)
        elif name == 'spd5118':
            try:
                v = int(open(f'{d}/temp1_input').read().strip()) / 1000.0
            except Exception:
                continue
            dimms[os.path.basename(d)] = round(v, 1)
    package = None
    for k, v in cpu.items():
        if k.lower().startswith('package id'):
            package = v
            break
    cores = {k: v for k, v in cpu.items() if k.lower().startswith('core')}
    return {
        'cpu_package_c': package,
        'cpu_max_core_c': max(cores.values()) if cores else None,
        'cpu_cores_c': cores,
        'ram_dimm_c': dimms,
        'ram_max_dimm_c': max(dimms.values()) if dimms else None,
        'ram_avg_dimm_c': round(sum(dimms.values()) / len(dimms), 1) if dimms else None,
    }


def read_meminfo():
    out = {}
    try:
        for line in open('/proc/meminfo'):
            k, v = line.split(':', 1)
            out[k] = int(v.strip().split()[0])
    except Exception:
        pass
    def gib(key):
        return round(out[key] / 1024 / 1024, 2) if key in out else None
    total = out.get('MemTotal', 0)
    avail = out.get('MemAvailable', 0)
    return {
        'host_mem_total_gib': gib('MemTotal'),
        'host_mem_available_gib': gib('MemAvailable'),
        'host_mem_used_gib': round((total - avail) / 1024 / 1024, 2) if total else None,
        'host_swap_total_gib': gib('SwapTotal'),
        'host_swap_free_gib': gib('SwapFree'),
    }


def read_cgroup():
    out = {}
    for f in ('memory.current', 'memory.peak'):
        try:
            out['model_' + f.replace('.', '_') + '_gib'] = round(int(open(f'{CG}/{f}').read()) / GIB, 2)
        except Exception:
            out['model_' + f.replace('.', '_') + '_gib'] = None
    return out


def gpu_from_widget():
    try:
        token = open(WIDGET_TOKEN).read().strip()
        req = urllib.request.Request('http://127.0.0.1:3391/status',
                                     headers={'Authorization': 'Bearer ' + token})
        s = json.load(urllib.request.urlopen(req, timeout=5))
        g = s.get('gpu') or {}
        return {
            'gpu_name': g.get('name'),
            'gpu_temp_c': g.get('temperature'),
            'gpu_util_pct': g.get('utilization'),
            'gpu_power_w': g.get('power'),
            'gpu_vram_used_mib': g.get('used'),
            'gpu_vram_total_mib': g.get('total'),
            'gpu_vram_reserved_mib': g.get('reserved'),
            'gpu_vram_free_mib': g.get('free'),
            'gpu_source': 'widget',
            'model_phase': s.get('phase'),
            'model_current': s.get('currentModel'),
            'model_active_requests': s.get('activeRequests'),
        }
    except Exception as e:
        return {'gpu_error': f'{type(e).__name__}: {e}'}


def gpu_from_nvidia_smi():
    try:
        p = subprocess.run(
            ['nvidia-smi', '--query-gpu=temperature.gpu,utilization.gpu,memory.used,memory.total,power.draw',
             '--format=csv,noheader,nounits'],
            capture_output=True, text=True, timeout=5)
        if p.returncode != 0:
            return {'gpu_error': 'nvidia-smi: ' + p.stderr.strip()[:200]}
        vals = [x.strip() for x in p.stdout.strip().split(',')]
        return {
            'gpu_temp_c': float(vals[0]) if vals[0] not in ('N/A', '') else None,
            'gpu_util_pct': float(vals[1]) if vals[1] not in ('N/A', '') else None,
            'gpu_vram_used_mib': float(vals[2]) if vals[2] not in ('N/A', '') else None,
            'gpu_vram_total_mib': float(vals[3]) if vals[3] not in ('N/A', '') else None,
            'gpu_power_w': float(vals[4]) if vals[4] not in ('N/A', '') else None,
            'gpu_source': 'nvidia-smi',
        }
    except Exception as e:
        return {'gpu_error': f'{type(e).__name__}: {e}'}


def sample(slug, interval):
    out = {'timestamp': iso_now(), 'epoch': time.time(), 'slug': slug, 'interval_s': interval}
    sid = f'{BENCH}/results/{slug}/session-id.txt'
    if os.path.exists(sid):
        out['session_id'] = open(sid).read().strip()
    out.update(hwmon_samples())
    out.update(read_meminfo())
    out.update(read_cgroup())
    gpu = gpu_from_widget()
    if 'gpu_error' in gpu:
        gpu = gpu_from_nvidia_smi()
    out.update(gpu)
    try:
        out['loadavg_1m'] = round(os.getloadavg()[0], 2)
    except Exception:
        pass
    return out


def main():
    slug = sys.argv[1]
    interval = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0
    outdir = f'{BENCH}/results/{slug}'
    os.makedirs(outdir, exist_ok=True)
    path = f'{outdir}/telemetry.jsonl'
    pidpath = f'{outdir}/telemetry.pid'
    with open(pidpath, 'w') as f:
        f.write(str(os.getpid()) + '\n')
    running = True
    def stop(signum=None, frame=None):
        nonlocal running
        running = False
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    with open(path, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'event': 'start', 'timestamp': iso_now(), 'slug': slug,
                            'interval_s': interval, 'pid': os.getpid()}, ensure_ascii=False) + '\n')
        f.flush()
        while running:
            try:
                f.write(json.dumps(sample(slug, interval), ensure_ascii=False) + '\n')
                f.flush()
            except Exception as e:
                f.write(json.dumps({'event': 'sample_error', 'timestamp': iso_now(),
                                    'error': f'{type(e).__name__}: {e}'}, ensure_ascii=False) + '\n')
                f.flush()
            time.sleep(interval)
        f.write(json.dumps({'event': 'stop', 'timestamp': iso_now(), 'slug': slug}, ensure_ascii=False) + '\n')
        f.flush()
    try:
        os.remove(pidpath)
    except Exception:
        pass


if __name__ == '__main__':
    main()
