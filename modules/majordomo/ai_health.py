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
    if (rule['remedy'], rule['reprobes']) != ('user-ollama-serve', '1') or int(rule['repeat_500']) < 2:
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
        return json.loads(reply.read())
    finally:
        conn.close()


def restart_user():
    if os.name != 'nt':
        raise OSError('Windows user install required')
    shell = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    subprocess.run([str(shell), '-NoProfile', '-NonInteractive', '-File', str(HERE / 'restart-user.ps1')],
                   check=True, timeout=35, stdout=subprocess.DEVNULL)


def matches(answer, row):
    if row['tolerance'] != 'case-space-period':
        raise ValueError('Unknown tolerance')
    return answer.strip().casefold().removesuffix('.') in row['expected'].split('|')


def check(home, api=local, restart=restart_user, rule=None):
    rule = rule or policy()
    probes = rows('ai-probes')
    log = Path(home) / 'ai-health.jsonl'
    timeout = int(rule['timeout_seconds'])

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
                                               if isinstance(m['name'], str) and m['name']))
                    if not names:
                        record('', 'inventory', phase, 'empty', start)
                    return names, 'pass'
                flag = 'pass' if matches(data['response'], probe) else 'scrambled'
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
                if probe['model'] not in ('*', model):
                    continue
                body = dict(model=model, prompt=probe['prompt'], stream=False, think=False,
                            options=dict(temperature=0, num_predict=16, num_ctx=4096))
                _, flag = request('generate', body, model, probe, phase)
                flags.add(flag)
                if flag == 'server':
                    break
        if flags & {'server', 'scrambled'}:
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


def tick(home):
    rule = policy()
    if rule['monitor'] != 'yes':
        return 'disabled'
    stamp = Path(home) / 'ai-health.last'
    if stamp.exists() and time.time() - stamp.stat().st_mtime < int(rule['interval_seconds']):
        return 'waiting'
    stamp.touch()
    result = check(home, rule=rule)
    stamp.write_text(result, encoding='utf8')
    return result
