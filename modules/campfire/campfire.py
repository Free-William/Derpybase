#!/usr/bin/env python3
"""Campfire relay: the team's phone chat without Google Drive or claude.ai.

One file, standard library only. Messages are rows in a SQLite file; homes are
read straight from the Self rows (team/Shared/selves/self-*.csv). It serves the
same Campfire page the claude.ai artifact uses, with a small shim so the page's
db/dictation/tts calls go to this relay and the phone's own browser instead.
If an Ollama model is reachable, Hearth's fill-in replies come from it.

  python campfire.py serve --selves PATH --db campfire.sqlite [--port 8787]
  python campfire.py say --as codex-beast [--to workshop] "text"
  python campfire.py inbox [--for workshop] [--since MINUTES] [--mark AGENT]

Every request needs the token in campfire.token (made on first run) as
`Authorization: Bearer ...` or `?t=...` once on the phone (kept in a cookie).
Reach it from a phone over a private network you trust (e.g. Tailscale serve
for HTTPS, which the phone's microphone needs). Do not expose it to the open
internet.
"""
import argparse, csv, glob, http.server, json, os, secrets, sqlite3, sys, time, urllib.request, uuid
from http.cookies import SimpleCookie
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
FIELDS = ("ts", "from", "as", "to", "text", "via", "kind", "reply_to")


def connect(path):
    con = sqlite3.connect(path, check_same_thread=False)
    con.execute("create table if not exists msgs (id text primary key, ts integer, body text)")
    con.execute("create table if not exists seen (id text, agent text, primary key(id, agent))")
    return con


def token():
    p = os.path.join(HERE, "campfire.token")
    if not os.path.exists(p):
        with open(p, "w") as f:
            f.write(secrets.token_urlsafe(24))
        os.chmod(p, 0o600)
    return open(p).read().strip()


def rows(con, since=0, limit=150):
    out = []
    for i, ts, body in con.execute("select id, ts, body from msgs where ts > ? order by ts desc limit ?", (since, limit)):
        m = json.loads(body)
        m["id"] = i
        m["seen_by"] = [a for (a,) in con.execute("select agent from seen where id=?", (i,))]
        out.append(m)
    return out[::-1]


def put(con, m, mid=None):
    m = {k: m[k] for k in FIELDS if k in m and m[k] is not None}
    m["ts"] = int(m.get("ts") or time.time() * 1000)
    m["text"] = str(m.get("text", ""))[:4000]
    mid = mid or uuid.uuid4().hex[:20]
    con.execute("insert or replace into msgs values (?,?,?)", (mid, m["ts"], json.dumps(m)))
    con.commit()
    return mid


def homes(selves):
    """Homes are the community rows of each Self file: no list in code."""
    out = []
    for f in sorted(glob.glob(os.path.join(selves, "self-*.csv"))):
        with open(f, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                e = r["entity"]
                if not e.startswith("community:"):
                    continue
                h = next((x for x in out if x["id"] == e[10:]), None)
                if not h:
                    h = {"id": e[10:], "order": len(out) + 1}
                    out.append(h)
                if r["attr"] in ("name", "colour", "archetype", "voice", "specialty"):
                    h[r["attr"]] = r["value"]
    for h in out:  # "Hearth (Ember)" -> name Hearth, short Ember
        n = h.get("name", h["id"])
        if "(" in n:
            h["name"], h["short"] = n.split("(")[0].strip(), n.split("(")[1].rstrip(")")
    return out


def ollama(prompt, model):
    req = urllib.request.Request("http://127.0.0.1:11434/api/generate", json.dumps(
        {"model": model, "prompt": prompt, "format": "json", "stream": False}).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(json.loads(r.read())["response"])


SHIM = r"""<script>
{const api=(p,o)=>fetch('/api/'+p,Object.assign({credentials:'same-origin',headers:{'Content-Type':'application/json'}},o)).then(r=>{if(!r.ok)throw{code:'unavailable',message:r.status};return r.json()});
const snap=(list)=>({docs:list.map(m=>({id:m.id,exists:true,data:()=>m,metadata:{fromCache:false}})),metadata:{fromCache:false,hasPendingWrites:false}});
const poll=(p,next,ms)=>{let on=true;const go=()=>api(p).then(l=>on&&next(snap(l))).catch(()=>{}).finally(()=>on&&setTimeout(go,document.hidden?15000:ms));go();return()=>{on=false}};
const col=name=>{const q={orderBy:()=>q,limit:()=>q,where:()=>q,onSnapshot:(n)=>poll(name,n,name==='msgs'?2500:60000),get:()=>api(name).then(snap),
  doc:(id=Math.random().toString(36).slice(2,12)+Date.now().toString(36))=>({id,set:d=>api(name,{method:'POST',body:JSON.stringify(Object.assign({},d,{id}))})})};return q};
const db={collection:col,doc:p=>col(p.split('/')[0]).doc(p.split('/')[1])};
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
const dict=SR&&(()=>{let r,ps=[],fs=[],ss=[];return{onPartial:f=>ps.push(f),onFinal:f=>fs.push(f),onState:f=>ss.push(f),
  start(){r=new SR();r.interimResults=true;r.continuous=false;r.lang=navigator.language||'en-US';
    r.onresult=e=>{for(let i=e.resultIndex;i<e.results.length;i++){const t=e.results[i][0].transcript;(e.results[i].isFinal?fs:ps).forEach(f=>f({text:t}))}};
    r.onend=()=>ss.forEach(f=>f({state:'idle',reason:'stopped'}));r.start();ss.forEach(f=>f({state:'listening'}));return Promise.resolve()},
  stop(){r&&r.stop();return Promise.resolve()}}})();
const tts=window.speechSynthesis&&{speak(lines){speechSynthesis.cancel();const L=Array.isArray(lines)?lines:[{text:lines}];
  const vs=speechSynthesis.getVoices().filter(v=>v.lang.startsWith((navigator.language||'en').slice(0,2)));const pick={buttery:0,airy:1,glassy:2,rounded:3};
  return Promise.all(L.map(l=>new Promise(res=>{const u=new SpeechSynthesisUtterance(l.text);if(vs.length)u.voice=vs[(pick[l.voice]||0)%vs.length];u.onend=u.onerror=res;speechSynthesis.speak(u)})))},
  stop(){speechSynthesis.cancel()},onState(){}};
const sample=window.CAMPFIRE_SAMPLE?Object.assign(()=>Promise.reject({code:'not_granted'}),{json:(p)=>api('sample',{method:'POST',body:JSON.stringify({prompt:p})})}):null;
const caps={db,dictation:dict||null,tts:tts||null,sample};
window.claude={use:n=>Promise.resolve(caps[n]??null)};}
</script>"""


def make_handler(con, args, tok):
    page = open(args.page, encoding="utf-8").read()
    flag = "<script>window.CAMPFIRE_SAMPLE=true</script>" if args.model else ""
    page = page.replace("<script>\n{", flag + SHIM + "<script>\n{", 1)

    class H(http.server.BaseHTTPRequestHandler):
        def authed(self):
            q = parse_qs(urlparse(self.path).query)
            c = SimpleCookie(self.headers.get("Cookie", ""))
            got = (self.headers.get("Authorization", "")[7:] or (q.get("t") or [""])[0]
                   or (c["cf"].value if "cf" in c else ""))
            return secrets.compare_digest(got, tok)

        def send(self, code, body, ctype="application/json", extra=None):
            b = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            if not self.authed():
                return self.send(401, {"error": "token"})
            u = urlparse(self.path)
            if u.path == "/":
                return self.send(200, page.encode(), "text/html; charset=utf-8",
                                 {"Set-Cookie": f"cf={tok}; Path=/; HttpOnly; SameSite=Strict; Max-Age=31536000"})
            if u.path == "/api/msgs":
                since = int((parse_qs(u.query).get("since") or ["0"])[0])
                return self.send(200, rows(con, since))
            if u.path == "/api/homes":
                return self.send(200, homes(args.selves))
            self.send(404, {"error": "not found"})

        def do_POST(self):
            if not self.authed():
                return self.send(401, {"error": "token"})
            n = int(self.headers.get("Content-Length") or 0)
            if n > 64_000:
                return self.send(413, {"error": "too big"})
            body = json.loads(self.rfile.read(n) or b"{}")
            p = urlparse(self.path).path
            if p == "/api/msgs":
                return self.send(200, {"id": put(con, body, body.get("id"))})
            if p == "/api/seen":
                con.execute("insert or ignore into seen values (?,?)", (body["id"], body["agent"]))
                con.commit()
                return self.send(200, {"ok": True})
            if p == "/api/sample" and args.model:
                try:
                    return self.send(200, ollama(str(body.get("prompt", ""))[:12000], args.model))
                except Exception as e:
                    return self.send(502, {"error": str(e)[:200]})
            self.send(404, {"error": "not found"})

        def log_message(self, *a):
            pass

    return H


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(HERE, "campfire.sqlite"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve")
    s.add_argument("--selves", required=True)
    s.add_argument("--page", default=os.path.join(HERE, "page.html"))
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8787)
    s.add_argument("--model", help="Ollama model for Hearth's fill-in replies, e.g. mistral-small:24b")
    w = sub.add_parser("say")
    w.add_argument("--as", dest="who", required=True)
    w.add_argument("--speak-for", dest="home")
    w.add_argument("--to", default="all")
    w.add_argument("--reply-to")
    w.add_argument("text")
    i = sub.add_parser("inbox")
    i.add_argument("--for", dest="home")
    i.add_argument("--since", type=float, default=60, help="minutes")
    i.add_argument("--mark", help="agent name to mark the shown messages seen by")
    a = ap.parse_args()
    con = connect(a.db)
    if a.cmd == "serve":
        tok = token()
        print(f"Campfire on http://{a.host}:{a.port}/?t={tok}", flush=True)
        http.server.ThreadingHTTPServer((a.host, a.port), make_handler(con, a, tok)).serve_forever()
    elif a.cmd == "say":
        print(put(con, {"from": a.who, "as": a.home, "to": a.to, "text": a.text, "via": "box", "kind": "reply" if a.reply_to else "say", "reply_to": a.reply_to}))
    else:
        since = int((time.time() - a.since * 60) * 1000)
        for m in rows(con, since, 500):
            if a.home and m.get("to") not in ("all", a.home):
                continue
            print(json.dumps(m, ensure_ascii=False))
            if a.mark:
                con.execute("insert or ignore into seen values (?,?)", (m["id"], a.mark))
        con.commit()


if __name__ == "__main__":
    main()
