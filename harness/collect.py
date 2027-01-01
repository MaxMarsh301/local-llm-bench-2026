#!/usr/bin/env python3
"""Collect metrics for one benchmark test from its isolated DSH session + model service DB."""
import collections
import datetime
import glob
import json
import os
import sqlite3
import subprocess
import sys
import time

ROOT = '/home/anton/projects/anton/anton-llm'
BENCH = f'{ROOT}/research/local-llm-bench/model-bench-v2'
DB = f'{ROOT}/data/state.sqlite3'


def read_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def iso(ms):
    return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone(datetime.timedelta(hours=3))).isoformat(timespec='seconds')


def summarize_telemetry(path, start_ms=None, end_ms=None):
    if not os.path.exists(path):
        return None
    samples = []
    for line in open(path, encoding='utf-8'):
        try:
            d = json.loads(line)
        except Exception:
            continue
        if 'event' in d:
            continue
        epoch = d.get('epoch')
        if isinstance(epoch, (int, float)) and start_ms is not None and end_ms is not None:
            sample_ms = epoch * 1000
            if sample_ms < start_ms or sample_ms > end_ms:
                continue
        samples.append(d)
    if not samples:
        return {'samples': 0, 'raw_path': path}
    def nums(key):
        return [d[key] for d in samples if isinstance(d.get(key), (int, float))]
    def mx(key):
        v = nums(key)
        return max(v) if v else None
    def mn(key):
        v = nums(key)
        return min(v) if v else None
    def avg(key):
        v = nums(key)
        return round(sum(v) / len(v), 2) if v else None
    return {
        'samples': len(samples),
        'first': samples[0].get('timestamp'),
        'last': samples[-1].get('timestamp'),
        'interval_s': samples[0].get('interval_s'),
        'max_cpu_package_c': mx('cpu_package_c'),
        'avg_cpu_package_c': avg('cpu_package_c'),
        'max_cpu_core_c': mx('cpu_max_core_c'),
        'max_ram_dimm_c': mx('ram_max_dimm_c'),
        'avg_ram_dimm_c': avg('ram_avg_dimm_c'),
        'max_gpu_temp_c': mx('gpu_temp_c'),
        'avg_gpu_temp_c': avg('gpu_temp_c'),
        'max_gpu_util_pct': mx('gpu_util_pct'),
        'max_gpu_power_w': mx('gpu_power_w'),
        'max_gpu_vram_used_mib': mx('gpu_vram_used_mib'),
        'min_host_mem_available_gib': mn('host_mem_available_gib'),
        'max_host_mem_used_gib': mx('host_mem_used_gib'),
        'max_model_memory_current_gib': mx('model_memory_current_gib'),
        'max_model_memory_peak_gib': mx('model_memory_peak_gib'),
        'raw_path': path,
    }


def main():
    slug = sys.argv[1]
    model_id = sys.argv[2]
    short = sys.argv[3] if len(sys.argv) > 3 else slug
    outdir = f'{BENCH}/results/{slug}'
    workspace = f'{BENCH}/workspaces/{slug}'
    home = f'{BENCH}/homes/{slug}'
    sid = open(f'{outdir}/session-id.txt', encoding='utf-8').read().strip()
    start_ms = int(open(f'{outdir}/start-ms.txt').read().strip())
    end_ms = int(open(f'{outdir}/end-ms.txt').read().strip())
    session_log = glob.glob(f'{home}/sessions/*/{sid}/session.v4.jsonl.zstd')[0]

    proc = subprocess.run(['zstd', '-dc', session_log], capture_output=True)
    events = []
    for line in proc.stdout.decode('utf-8', 'replace').splitlines():
        try:
            events.append(json.loads(line))
        except Exception:
            pass

    types = collections.Counter(e.get('type') for e in events)
    assistant = [e for e in events if e.get('type') == 'assistant/message']
    tool_calls = [e for e in events if e.get('type') == 'tool/call']
    turn_ends = [e for e in events if e.get('type') == 'turn/end']
    step_starts = {}
    for e in events:
        if e.get('type') == 'step/start':
            d = e.get('data') or {}
            step_starts[(d.get('turn'), d.get('step'))] = e.get('time')
    usage = {'inputTokens': 0, 'outputTokens': 0, 'totalTokens': 0, 'cacheReadTokens': 0}
    for e in assistant:
        u = (e.get('data') or {}).get('usage') or {}
        for k in usage:
            v = u.get(k)
            if isinstance(v, (int, float)):
                usage[k] += v

    final_text = ''
    for e in reversed(assistant):
        content = ((e.get('data') or {}).get('message') or {}).get('content') or []
        texts = [c.get('text', '') for c in content if isinstance(c, dict) and c.get('type') == 'text']
        if texts:
            final_text = '\n'.join(texts)
            break
    with open(f'{outdir}/final-answer.md', 'w', encoding='utf-8') as f:
        f.write(final_text + '\n')

    tool_names = collections.Counter(e.get('data', {}).get('name') for e in tool_calls)
    summary = {
        'session_id': sid,
        'session_log': session_log,
        'event_types': dict(types),
        'assistant_messages': len(assistant),
        'tool_calls': len(tool_calls),
        'tool_names': dict(tool_names),
        'usage_from_events': usage,
        'turn_ends': turn_ends,
    }
    with open(f'{outdir}/session-summary.json', 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
        f.write('\n')
    telemetry = summarize_telemetry(f'{outdir}/telemetry.jsonl', start_ms, end_ms)

    # Model service request log for this model within the test wall interval.
    con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    con.row_factory = sqlite3.Row
    rows = con.execute(
        'SELECT id,status,started_at,ended_at,metrics FROM requests '
        'WHERE started_at>=? AND started_at<=? ORDER BY started_at', (start_ms, end_ms + 60000)
    ).fetchall()
    con.close()
    reqs = []
    other_model = []
    for r in rows:
        m = json.loads(r['metrics'])
        if m.get('model') != model_id:
            other_model.append({'id': r['id'], 'status': r['status'], 'model': m.get('model')})
            continue
        reqs.append({
            'id': r['id'], 'status': r['status'],
            'started_at': iso(r['started_at']),
            'ended_at': iso(r['ended_at']) if r['ended_at'] else None,
            'metrics': m,
        })
    completed = [x for x in reqs if x['status'] == 'completed']
    rejected = [x for x in reqs if x['status'] == 'rejected']
    failed = [x for x in reqs if x['status'] not in ('completed', 'rejected')]
    last_turn = turn_ends[-1] if turn_ends else None
    turn_reason = ((last_turn or {}).get('data') or {}).get('reason')
    turn_error = turn_reason.get('error') if isinstance(turn_reason, dict) and turn_reason.get('kind') == 'error' else None
    output_tokens = sum(x['metrics'].get('outputTokens', 0) for x in completed)
    decode_ms = sum(max(0, x['metrics'].get('durationMs', 0) - x['metrics'].get('firstTokenMs', 0)) for x in completed)
    uncached = sum(max(0, x['metrics'].get('inputTokens', 0) - x['metrics'].get('cachedTokens', 0)) for x in completed)
    first_ms = sum(x['metrics'].get('firstTokenMs', 0) for x in completed)
    sum_llm_ms = sum(x['metrics'].get('durationMs', 0) for x in completed)
    external = model_id == 'deepseek-flash'
    remote_timing = None
    if external:
        # The remote DeepSeek route has no rows in the local model-service DB.
        # Derive TTFT/decode timing from the DSH stream event timestamps.
        # TTFT includes transport/queueing, unlike local engine prefill time.
        completed = assistant
        rejected = []
        failed = []
        output_tokens = usage['outputTokens']
        ttfts = []
        decodes = []
        llm_ms_list = []
        uncached_list = []
        for e in assistant:
            d = e.get('data') or {}
            u = d.get('usage') or {}
            start = step_starts.get((d.get('turn'), d.get('step')))
            times = []
            for x in (d.get('stream') or []):
                t = x.get('time') if x.get('time') is not None else x.get('time0')
                if isinstance(t, (int, float)):
                    times.append(t)
            if start is None or not times:
                continue
            first = min(times)
            last = max(times)
            if first < start or last < first:
                continue
            ttfts.append(first - start)
            decodes.append(last - first)
            llm_ms_list.append(last - start)
            uncached_list.append(u.get('inputTokens') or 0)
        ttft_sum = sum(ttfts)
        decode_sum = sum(decodes)
        output_timed = sum(((e.get('data') or {}).get('usage') or {}).get('outputTokens', 0) for e in assistant)
        decode_ms = decode_sum
        uncached = usage['inputTokens']
        first_ms = ttft_sum
        sum_llm_ms = sum(llm_ms_list)
        provider = 'deepseek-official'
        remote_timing = {
            'source': 'DSH stream chunk timestamps; TTFT includes network/queue',
            'calls_with_timing': len(ttfts),
            'ttft_ms_avg': round(ttft_sum / len(ttfts), 2) if ttfts else None,
            'ttft_ms_p50': round(sorted(ttfts)[len(ttfts) // 2], 2) if ttfts else None,
            'decode_ms_avg': round(decode_sum / len(decodes), 2) if decodes else None,
            'output_tokens_per_call_avg': round(output_timed / len(assistant), 2) if assistant else None,
            'uncached_input_tokens_per_call_avg': round(sum(uncached_list) / len(uncached_list), 2) if uncached_list else None,
            'decode_tokens_per_second_weighted': round(output_tokens / (decode_sum / 1000), 2) if decode_sum > 0 else None,
            'prefill_tokens_per_second_ttft_basis': round(usage['inputTokens'] / (ttft_sum / 1000), 2) if ttft_sum > 0 else None,
        }
    else:
        provider = 'anton-local-bench'

    html = f'{workspace}/store/index.html'
    report = f'{workspace}/store/REPORT.md'
    html_info = {}
    for key, path in (('html', html), ('report', report)):
        if os.path.exists(path):
            st = os.stat(path)
            data = open(path, 'rb').read()
            html_info[key] = {
                'path': path,
                'bytes': st.st_size,
                'lines': data.count(b'\n') + (0 if data.endswith(b'\n') else 1),
                'mtime': iso(st.st_mtime * 1000),
                'mtime_ms': int(st.st_mtime * 1000),
                'ready_seconds': round((st.st_mtime * 1000 - start_ms) / 1000, 3),
            }
    if turn_error:
        status = 'error'
    elif html_info.get('report') and final_text and turn_reason:
        status = 'completed'
    else:
        status = 'incomplete'

    metrics = {
        'short': short,
        'status': status,
        'turn_reason': turn_reason,
        'session_id': sid,
        'provider': provider,
        'model': model_id,
        'environment': 'clean DSH web, agent preset standard, isolated DSH_HOME/workspace',
        'start': iso(start_ms),
        'end': iso(end_ms),
        'wall_seconds': round((end_ms - start_ms) / 1000, 3),
        'calls_completed': len(completed),
        'assistant_messages_from_events': len(assistant),
        'calls_rejected': len(rejected),
        'calls_failed': len(failed),
        'external_other_model_requests': other_model,
        'output_tokens': output_tokens,
        'decode_time_seconds': round(decode_ms / 1000, 3),
        'decode_tokens_per_second': round(output_tokens / (decode_ms / 1000), 2) if decode_ms > 0 else None,
        'uncached_prompt_tokens': uncached,
        'prefill_time_seconds': round(first_ms / 1000, 3),
        'prefill_tokens_per_second': round(uncached / (first_ms / 1000), 2) if first_ms > 0 else None,
        'sum_llm_time_seconds': round(sum_llm_ms / 1000, 3),
        'wall_minus_llm_seconds': round((end_ms - start_ms) / 1000 - sum_llm_ms / 1000, 3),
        'usage_from_events': usage,
        'telemetry': telemetry,
        'tool_calls': len(tool_calls),
        'tool_names': dict(tool_names),
        'turn_ends': turn_ends,
        'html': html_info.get('html'),
        'report': html_info.get('report'),
        'requests': reqs,
        'errors': [
            *({'id': x['id'], 'status': x['status'], 'error': x['metrics'].get('error')} for x in rejected + failed),
            *([{'phase': 'turn', 'error': turn_error}] if turn_error else []),
        ],
        'remote_timing': remote_timing,
    }
    with open(f'{outdir}/metrics.json', 'w', encoding='utf-8') as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps({k: metrics[k] for k in ('short', 'status', 'wall_seconds', 'calls_completed',
                                              'calls_rejected', 'output_tokens', 'decode_tokens_per_second',
                                              'html', 'report', 'tool_calls')}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
