"""Send a Carry trial's forms to local Ollama models as fresh receivers.

    python modules/carry/run_ollama.py t6 qwen2.5:3b granite3.3:8b phi4:14b [--host http://localhost:11434]

Each (form, model) pair is one fresh call: ask.md + form-<name>.md, no system prompt,
no history. Replies are written verbatim to trials/<trial>/replies/<form>-<model>.md
with a header line. Stdlib only. It never reads key.csv, so the receiver stays blind.
"""
import argparse
import json
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent


def ask(host, model, prompt):
    body = json.dumps({"model": model, "prompt": prompt, "stream": False,
                       "options": {"temperature": 0.2}}).encode()
    req = urllib.request.Request(host.rstrip("/") + "/api/generate", body,
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read())["response"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("trial")
    p.add_argument("models", nargs="+")
    p.add_argument("--host", default="http://localhost:11434")
    a = p.parse_args()
    tdir = HERE / "trials" / a.trial
    head = (tdir / "ask.md").read_text(encoding="utf-8")
    out = tdir / "replies"
    out.mkdir(exist_ok=True)
    for form in sorted(tdir.glob("form-*.md")):
        name = form.stem[5:]
        for model in a.models:
            t0 = time.time()
            reply = ask(a.host, model, head + form.read_text(encoding="utf-8"))
            safe = model.replace(":", "-").replace("/", "-")
            stamp = time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime())
            (out / f"{name}-{safe}.md").write_text(
                f"receiver: {model} (ollama, fresh call, no tools) | form: {name} | {stamp} | {time.time() - t0:.0f}s\n\n{reply.strip()}\n",
                encoding="utf-8")
            print(name, model, "ok")


if __name__ == "__main__":
    main()
