# SPDX-License-Identifier: Apache-2.0
"""Power BI import ladder with the local model unloaded (fairness rerun).

Usage: python pbi_free.py ROUND_DIR OUT_JSONL CAPTURE_DIR DATASET [DATASET ...]
For each dataset folder: checks Ollama holds no model, records free RAM, runs pbi_engine.py
(the watchdog stops Power BI below 1.5 GB free so BEAST stays healthy), then writes captures.
"""
import json, subprocess, sys, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = HERE / 'pbi_engine.py'
WATCHDOG = HERE / 'pbi_watchdog.ps1'


def free_gb():
    out = subprocess.run(['powershell', '-NoProfile', '-Command',
                          '(Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory).AvailableMBytes/1KB'],
                         capture_output=True, text=True).stdout.strip()
    return round(float(out), 1)


def wsl_gb():
    out = subprocess.run(['powershell', '-NoProfile', '-Command',
                          '((Get-Process vmmemWSL -ea 0 | measure WorkingSet64 -Sum).Sum)/1GB'],
                         capture_output=True, text=True).stdout.strip()
    return round(float(out or 0), 1)


def ollama_models():
    try:
        with urllib.request.urlopen('http://127.0.0.1:11434/api/ps', timeout=3) as r:
            return [m['name'] for m in json.load(r).get('models', [])]
    except Exception:
        return []


def main():
    rnd, out, caps = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    caps.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[4:]:
        folder = rnd / name
        loaded = ollama_models()
        for m in loaded:        # unload anything a voice or agent loaded since the last rung
            req = urllib.request.Request('http://127.0.0.1:11434/api/generate',
                                         data=json.dumps({'model': m, 'keep_alive': 0}).encode(),
                                         headers={'Content-Type': 'application/json'})
            urllib.request.urlopen(req, timeout=60).read()
        time.sleep(5)
        start = dict(dataset=name, kind='start', at=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),
                     free_ram_gb=free_gb(), other_wsl_vm_gb=wsl_gb(), ollama_models_before=loaded, ollama_models_now=ollama_models())
        print(json.dumps(start), flush=True)
        with out.open('a', encoding='utf8') as f:
            f.write(json.dumps(start) + '\n')
        before = len(out.read_text(encoding='utf8').splitlines())
        dog = subprocess.Popen(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(WATCHDOG)])
        try:
            subprocess.run([sys.executable, str(ENGINE), str(folder), str(rnd / f'pbi-free-{name}'), str(out)], check=False)
        finally:
            time.sleep(1)
        lines = [json.loads(l) for l in out.read_text(encoding='utf8').splitlines()[before:]]
        stopped = [l for l in (rnd / 'pbi-watchdog.log').read_text(encoding='utf8').splitlines()
                   if l[:16] >= start['at'][:16]] if (rnd / 'pbi-watchdog.log').exists() else []
        ref = next((l for l in lines if l.get('kind') == 'refresh'), None)
        if ref is None:
            ref = dict(dataset=name, kind='refresh', runs_ms=[], tables={},
                       error='Power BI Desktop stopped by the memory watchdog below 1.5 GB free' if stopped
                       else 'Power BI Desktop exited before refreshing')
            with out.open('a', encoding='utf8') as f:
                f.write(json.dumps(ref) + '\n')
        ref['at'] = start['at']
        ds, scale = ('nyc-311', '2000000') if name == 'nyc-final' else ('gearwell-bonkers', name[1:])
        src = (f"Power BI Desktop local engine over XMLA (ADOMD), timer around each DAX batch: engine time without render; "
               f"model unloaded (Ollama held no model, voices paused), available_ram_gb_at_start={start['free_ram_gb']} docker_vm_gb={start['other_wsl_vm_gb']}")
        for l in lines:
            if l.get('kind') != 'move':
                continue
            cap = dict(at=start['at'], machine='beast', dataset=ds, scale=scale, move=l['move'], engine='pbi-import-engine',
                       source=src, runs=l['runs'], errors=[l['error']] if l['error'] else [])
            (caps / f"{ds}-{scale}-pbi-import-engine-{l['move']}.json").write_text(json.dumps(cap), encoding='utf8')
        print(name, 'refresh', ref.get('runs_ms'), ref.get('error'), 'free at start', start['free_ram_gb'], flush=True)
        if ref.get('error'):
            print('stopping the ladder: Power BI broke at', name, flush=True)
            break
        dog.wait(timeout=180)


if __name__ == '__main__':
    main()
