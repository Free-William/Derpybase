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
_NO_DIGEST = object()
_REQUIRED_FLAGS = ('pass', 'scrambled', 'truncated', 'server', 'incomplete', 'api_error',
                   'model_mismatch', 'empty_eval', 'cpu_only', 'partial_vram',
                   'vram_unknown', 'unprobed', 'empty', 'unknown')


def _read_rows(name):
    with (HERE / 'rows' / (name + '.csv')).open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def rows(name):
    return _read_rows(name)


def _strict_int(value):
    if isinstance(value, bool):
        raise ValueError('Boolean is not an integer')
    if isinstance(value, int):
        return value
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Expected integer string')
    return int(value)


def validate_policy(rule):
    if not isinstance(rule, dict):
        raise ValueError('Invalid health policy')
    try:
        repeat_500 = _strict_int(rule['repeat_500'])
        timeout = _strict_int(rule['timeout_seconds'])
        interval = _strict_int(rule['interval_seconds'])
        min_vram_pct = _strict_int(rule['min_vram_pct'])
        notify = set(rule['notify'].split('|'))
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise ValueError('Invalid health policy') from exc
    if ((rule.get('remedy'), rule.get('reprobes')) != ('user-ollama-serve', '1')
            or repeat_500 < 2 or timeout <= 0 or interval <= 0
            or not 1 <= min_vram_pct <= 100
            or rule.get('initial_keep_alive') != '5s'
            or not notify <= {'escalate', 'restart_failed', 'inconclusive', 'flagged'}
            or any(rule.get(k) not in ('yes', 'no') for k in ('monitor', 'restart', 'require_vram'))):
        raise ValueError('Invalid health policy')
    return rule


def policy():
    rule, = rows('ai-health')
    return validate_policy(rule)


def flag_rules():
    table = {}
    for row in _read_rows('ai-flags'):
        flag = (row.get('flag') or '').strip()
        if (not flag or flag in table
                or row.get('verdict') not in ('pass', 'flagged', 'inconclusive')
                or row.get('stop_phase') not in ('yes', 'no')
                or not (row.get('why') or '').strip()):
            raise ValueError('Invalid health flag row')
        table[flag] = row
    if not set(_REQUIRED_FLAGS) <= set(table):
        raise ValueError('Missing required health flag rows')
    return table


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


def _has_error(data):
    return isinstance(data, dict) and 'error' in data and data['error'] not in (None, '', False)


def _canon_model(name):
    if not isinstance(name, str) or not name or any(c.isspace() or ord(c) < 32 for c in name):
        return None
    tail = name.rsplit('/', 1)[-1]
    if tail.startswith(':') or tail.endswith(':'):
        return None
    return name if ':' in tail else name + ':latest'


def _same_model(returned, requested):
    left, right = _canon_model(returned), _canon_model(requested)
    return left is not None and left == right


def _valid_digest(value):
    return isinstance(value, str) and bool(value) and not any(c.isspace() or ord(c) < 32 for c in value)


def _normalize_answer(answer):
    if not isinstance(answer, str):
        raise TypeError('Answer must be a string')
    if answer.endswith('\r\n'):
        answer = answer[:-2]
    elif answer.endswith('\n'):
        answer = answer[:-1]
    return answer.strip(' \t').casefold().removesuffix('.').strip(' \t')


def matches(answer, row):
    if row['tolerance'] != 'case-space-period':
        raise ValueError('Unknown tolerance')
    expected = [item.strip().casefold().removesuffix('.').strip() for item in row['expected'].split('|')]
    if not all(expected):
        raise ValueError('Empty expected answer')
    return _normalize_answer(answer) in expected


def residency(api, model, timeout, min_vram_pct=50, expected_digest=None):
    # A failed observation is not evidence that generation needs a restart.
    target = _canon_model(model)
    if target is None or (expected_digest is not None and not _valid_digest(expected_digest)):
        return 'vram_unknown'
    try:
        data = api('ps', None, timeout)
        if not isinstance(data, dict) or _has_error(data):
            return 'vram_unknown'
        models = data['models']
        if not isinstance(models, list):
            return 'vram_unknown'
        matched = []
        for item in models:
            if not isinstance(item, dict) or _has_error(item):
                return 'vram_unknown'
            name_canon = _canon_model(item.get('name'))
            if name_canon is None:
                return 'vram_unknown'
            model_canon = _canon_model(item['model']) if 'model' in item else None
            if 'model' in item and model_canon is None:
                return 'vram_unknown'
            if name_canon == target or model_canon == target:
                matched.append((item, name_canon, model_canon))
        (entry, name_canon, model_canon), = matched
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, AttributeError):
        return 'vram_unknown'
    if name_canon != target or (model_canon is not None and model_canon != target):
        return 'vram_unknown'
    if 'digest' in entry and not _valid_digest(entry['digest']):
        return 'vram_unknown'
    if expected_digest is not None and entry.get('digest') != expected_digest:
        return 'vram_unknown'
    size_vram = entry.get('size_vram')
    if type(size_vram) is not int or size_vram < 0:
        return 'vram_unknown'
    if size_vram == 0:
        return 'cpu_only'
    if 'size' in entry:
        total = entry['size']
        if type(total) is not int or total <= 0 or size_vram > total:
            return 'vram_unknown'
        if size_vram * 100 < min_vram_pct * total:
            return 'partial_vram'
    return 'pass'


def check(home, api=None, restart=None, rule=None):
    api = local if api is None else api
    restart = restart_user if restart is None else restart
    rule = validate_policy(policy() if rule is None else rule)
    fmap = flag_rules()
    probes = rows('ai-probes')
    for probe in probes:
        if (not all(isinstance(probe.get(k), str) and probe[k].strip() for k in ('model', 'id', 'prompt'))
                or (probe['model'] != '*' and _canon_model(probe['model']) is None)):
            raise ValueError('Invalid probe row')
        matches('', probe)  # validate before any I/O with the server
    log = Path(home) / 'ai-health.jsonl'
    timeout = _strict_int(rule['timeout_seconds'])
    min_vram_pct = _strict_int(rule['min_vram_pct'])

    def record(model, probe, phase, flag, start):
        event = dict(utc=datetime.now(timezone.utc).isoformat(), model=model, probe=probe,
                     phase=phase, flag=flag, passed=flag == 'pass',
                     ms=round(1000 * (time.monotonic() - start)))
        with log.open('a', encoding='utf8') as f:
            print(json.dumps(event), file=f)

    def request(path, body, model, probe, phase, digests=None):
        for attempt in range(1, _strict_int(rule['repeat_500']) + 1):
            start = time.monotonic()
            try:
                data = api(path, body, timeout)
                if not isinstance(data, dict):
                    raise TypeError('Expected JSON object')
                if path == 'tags':
                    if _has_error(data):
                        record('', 'inventory', phase, 'api_error', start)
                        return None, 'api_error'
                    if not isinstance(data['models'], list):
                        raise TypeError('Expected model list')
                    names, seen_digests = [], {}
                    for item in data['models']:
                        if not isinstance(item, dict):
                            raise TypeError('Expected model record')
                        if _has_error(item):
                            record('', 'inventory', phase, 'api_error', start)
                            return None, 'api_error'
                        name = item.get('name')
                        canon = _canon_model(name)
                        if canon is None:
                            raise ValueError('Unidentifiable inventory model')
                        if 'model' in item and not _same_model(item['model'], name):
                            record('', 'inventory', phase, 'model_mismatch', start)
                            return None, 'model_mismatch'
                        if 'digest' in item:
                            digest = item['digest']
                            if not _valid_digest(digest):
                                raise ValueError('Invalid inventory digest')
                        else:
                            digest = _NO_DIGEST
                        if canon not in seen_digests:
                            names.append(name)
                            seen_digests[canon] = digest
                        elif seen_digests[canon] != digest:
                            raise ValueError('Conflicting inventory digest')
                    if not names:
                        record('', 'inventory', phase, 'empty', start)
                    digests = {k: v for k, v in seen_digests.items() if v is not _NO_DIGEST}
                    return (names, digests), 'pass'
                if _has_error(data):
                    flag = 'api_error'
                elif 'model' in data and not _same_model(data['model'], model):
                    flag = 'model_mismatch'
                elif 'done' in data and data['done'] is not True:
                    flag = 'incomplete'
                elif 'done_reason' in data and data['done_reason'] != 'stop':
                    flag = 'truncated' if data['done_reason'] == 'length' else 'incomplete'
                elif 'eval_count' in data and (type(data['eval_count']) is not int or data['eval_count'] <= 0):
                    flag = 'empty_eval'
                else:
                    flag = 'pass' if matches(data['response'], probe) else 'scrambled'
                if flag == 'pass' and rule['require_vram'] == 'yes':
                    expected_digest = None if digests is None else digests.get(_canon_model(model))
                    flag = residency(api, model, timeout, min_vram_pct=min_vram_pct,
                                     expected_digest=expected_digest)
            except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, AttributeError) as exc:
                code = getattr(exc, 'code', None)
                flag = 'http_%s' % code if code else 'unknown'
                if code == 500 and attempt == _strict_int(rule['repeat_500']):
                    flag = 'server'
            record(model, probe['id'], phase, flag, start)
            if flag != 'http_500':
                return None, flag

    def sweep(phase, inventory):
        if inventory is None:
            inventory, flag = request('tags', None, '', {'id': 'inventory'}, phase)
            if not inventory or not inventory[0]:
                verdict = fmap.get(flag, {}).get('verdict', 'inconclusive')
                return None, 'flagged' if verdict == 'flagged' else 'inconclusive'
        models, digests = inventory
        flags = set()
        for model in models:
            matched = 0
            for probe in probes:
                if probe['model'] != '*' and not _same_model(probe['model'], model):
                    continue
                matched += 1
                body = dict(model=model, prompt=probe['prompt'], stream=False, think=False,
                            options=dict(temperature=0, num_predict=16, num_ctx=4096))
                if phase == 'initial' and rule['restart'] == 'yes':
                    body['keep_alive'] = rule['initial_keep_alive']
                _, flag = request('generate', body, model, probe, phase, digests)
                flags.add(flag)
                if fmap.get(flag, {}).get('stop_phase') == 'yes':
                    return inventory, 'flagged'
            if not matched:
                record(model, 'coverage', phase, 'unprobed', time.monotonic())
                flags.add('unprobed')
        if any(fmap.get(flag, {}).get('verdict') == 'flagged' for flag in flags):
            return inventory, 'flagged'
        return inventory, 'ok' if flags == {'pass'} else 'inconclusive'

    inventory, state = sweep('initial', None)
    if state != 'flagged' or rule['restart'] != 'yes':
        return state
    start = time.monotonic()
    try:
        restart()
    except (OSError, subprocess.SubprocessError):
        record('', 'restart', 'remedy', 'restart_failed', start)
        return 'restart_failed'
    record('', 'restart', 'remedy', 'pass', start)
    _, state = sweep('reprobe', inventory)
    return {'ok': 'recovered', 'flagged': 'escalate', 'inconclusive': 'inconclusive'}[state]


def tick(home, notify=None, now=None):
    rule = policy()
    if rule['monitor'] != 'yes':
        return 'disabled'
    stamp = Path(home) / 'ai-health.last'
    sent = Path(home) / 'ai-health.notified'
    now = time.time() if now is None else now
    waiting = stamp.exists() and 0 <= now - stamp.stat().st_mtime < _strict_int(rule['interval_seconds'])
    if waiting:
        result = stamp.read_text(encoding='utf8').strip()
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
