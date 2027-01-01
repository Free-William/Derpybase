"""Local Ollama checks for the existing link tick. No pulls or raw output logs."""
import csv
import http.client
import json
import os
from pathlib import Path
import subprocess
import time
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent


def rows(name):
    with (HERE / 'rows' / (name + '.csv')).open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def policy():
    rule, = rows('ai-health')
    if ((rule['remedy'], rule['reprobes']) != ('user-ollama-serve', '1')
            or int(rule['repeat_500']) < 2 or int(rule['timeout_seconds']) <= 0
            or int(rule['interval_seconds']) <= 0
            or rule['initial_keep_alive'] != '5s'
            or not set(rule['notify'].split('|')) <= {'escalate', 'restart_failed', 'inconclusive', 'flagged'}
            or any(rule[k] not in ('yes', 'no') for k in ('monitor', 'restart', 'require_vram'))):
        raise ValueError('Invalid health policy')
    return rule


def local(path, body, timeout):
    # No proxy, redirects or configurable remote target.
    conn = http.client.HTTPConnection('127.0.0.1', 11434, timeout=timeout)
    try:
        conn.request('GET' if body is None else 'POST', '/api/' + path,
                     None if body is None else json.dumps(body), {'Content-Type': 'application/json'})
        reply = conn.getresponse()
        if reply.status != 200:
            from urllib.error import HTTPError
            raise HTTPError(path, reply.status, reply.reason, {}, None)
        limit = 4 * 1024 * 1024
        raw = reply.read(limit + 1)
        if len(raw) > limit:
            raise ValueError('Oversize Ollama response')
        return json.loads(raw)
    finally:
        conn.close()


def restart_user():
    if os.name != 'nt' or not os.environ.get('SystemRoot'):
        raise OSError('Windows user install required')
    shell = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    subprocess.run([str(shell), '-NoProfile', '-NonInteractive', '-File', str(HERE / 'restart-user.ps1')],
                   check=True, timeout=50, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def matches(answer, row):
    if row['tolerance'] != 'case-space-period':
        raise ValueError('Unknown tolerance')
    expected = [item.strip().casefold().removesuffix('.').strip() for item in row['expected'].split('|')]
    if not all(expected):
        raise ValueError('Empty expected answer')
    return answer.strip().casefold().removesuffix('.').strip() in expected


def residency(api, model, timeout):
    # A failed observation is not evidence that generation needs a restart.
    try:
        models = api('ps', None, timeout)['models']
        if not isinstance(models, list):
            return 'vram_unknown'
        size, = [m.get('size_vram') for m in models if m.get('name') == model]
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, AttributeError):
        return 'vram_unknown'
    if type(size) is not int or size < 0:
        return 'vram_unknown'
    return 'pass' if size else 'cpu_only'


def check(home, api=None, restart=None, rule=None):
    api = local if api is None else api
    restart = restart_user if restart is None else restart
    rule = rule or policy()
    probes = rows('ai-probes')
    for probe in probes:
        matches('', probe)  # validate before any I/O with the server
    log = Path(home) / 'ai-health.jsonl'
    timeout = int(rule['timeout_seconds'])

    if timeout <= 0:
        raise ValueError('Nonpositive timeout')

    def record(model, probe, phase, flag, start):
        event = dict(utc=datetime.now(timezone.utc).isoformat(), model=model, probe=probe,
                     phase=phase, flag=flag, passed=flag == 'pass',
                     ms=round(1000 * (time.monotonic() - start)))
        with log.open('a', encoding='utf8') as f:
            print(json.dumps(event), file=f)

    def request(path, body, model, probe, phase):
        for attempt in range(1, int(rule['repeat_500']) + 1):
            start = time.monotonic()
            try:
                data = api(path, body, timeout)
                if path == 'tags':
                    names = list(dict.fromkeys(m['name'] for m in data['models']
                                               if isinstance(m, dict) and isinstance(m.get('name'), str) and m['name'].strip()))
                    if not names:
                        record('', 'inventory', phase, 'empty', start)
                    return names, 'pass'
                flag = 'pass' if matches(data['response'], probe) else 'scrambled'
                if flag == 'pass' and rule['require_vram'] == 'yes':
                    flag = residency(api, model, timeout)
            except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, AttributeError) as exc:
                code = getattr(exc, 'code', None)
                flag = 'http_%s' % code if code else 'unknown'
                if code == 500 and attempt == int(rule['repeat_500']):
                    flag = 'server'
            record(model, probe['id'], phase, flag, start)
            if flag != 'http_500':
                return None, flag

    def sweep(phase, models):
        if models is None:
            models, flag = request('tags', None, '', {'id': 'inventory'}, phase)
            if not models:
                return models, 'flagged' if flag == 'server' else 'inconclusive'
        flags = set()
        for model in models:
            for probe in probes:
                if probe['model'] not in ('*', model, model.removesuffix(':latest')):
                    continue
                body = dict(model=model, prompt=probe['prompt'], stream=False, think=False,
                            options=dict(temperature=0, num_predict=16, num_ctx=4096))
                if phase == 'initial' and rule['restart'] == 'yes':
                    body['keep_alive'] = rule['initial_keep_alive']
                _, flag = request('generate', body, model, probe, phase)
                flags.add(flag)
                if flag == 'server':
                    return models, 'flagged'
        if 'scrambled' in flags:
            return models, 'flagged'
        return models, 'ok' if flags == {'pass'} else 'inconclusive'

    models, state = sweep('initial', None)
    if state != 'flagged' or rule['restart'] != 'yes':
        return state
    start = time.monotonic()
    try:
        restart()
    except (OSError, subprocess.SubprocessError):
        record('', 'restart', 'remedy', 'restart_failed', start)
        return 'restart_failed'
    record('', 'restart', 'remedy', 'pass', start)
    _, state = sweep('reprobe', models)
    return {'ok': 'recovered', 'flagged': 'escalate', 'inconclusive': 'inconclusive'}[state]


def tick(home, notify=None, now=None):
    rule = policy()
    if rule['monitor'] != 'yes':
        return 'disabled'
    stamp = Path(home) / 'ai-health.last'
    sent = Path(home) / 'ai-health.notified'
    now = time.time() if now is None else now
    waiting = stamp.exists() and 0 <= now - stamp.stat().st_mtime < int(rule['interval_seconds'])
    if waiting:
        result = stamp.read_text(encoding='utf8')
    else:
        result = check(home, rule=rule)
        # Commit only completed sweeps. A notice failure must never repeat the restart.
        pending = stamp.with_suffix('.tmp')
        pending.write_text(result, encoding='utf8')
        os.utime(pending, (now, now))
        pending.replace(stamp)
    if result in rule['notify'].split('|'):
        if notify is not None and not sent.exists():
            notify('Majordomo local AI health reported ' + result + '. Check ai-health.jsonl on this box.')
            sent.touch()
    elif result in ('ok', 'recovered'):
        sent.unlink(missing_ok=True)
    return 'waiting' if waiting else result
