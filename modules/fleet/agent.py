# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The fleet's agent: what runs inside each VM, so it joins the switchboard as a box of its own.

It never holds the team's Drive sign-in. Its host links it to the bus one of two ways:
  http   the host's relay (QEMU VMs): GET /bus, GET /bus/<name>, PUT /bus/<name>, with the VM's token;
  pipe   the host runs each tick through stdin and stdout (WSL): no shared folder, no network.
Either way the host decides who the VM is: it puts a file on the bus only if the file's writer is the VM's own
member id. So a VM can't write as anyone else, even with root inside the VM.

One `tick` is one pass, the same as a box's switchboard tick: sync the bus down, fold it, beat if quiet, claim
open work that names this VM's box, run settled claims with a built-in job, report, and sync new files up.
The built-in jobs are what a fresh Linux box is good for and nothing else: `job:probe` (what this VM is) and
`job:kernel-suite` (the reference kernel's witness suite on a clean machine). Other work is left for an agent the
host starts, and only if our human switched that on.

Standard library only, Python 3.9 or later. Copied into the VM by its host with the switchboard's own files.
"""
import argparse
import base64
import json
import os
import platform
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.environ.get("DERPY_CODE", os.path.abspath(os.path.join(HERE, "..", "..")))
sys.path.insert(0, os.path.join(CODE, "modules", "switchboard"))
import switchboard as sb  # noqa: E402

JOBS = ("job:probe", "job:kernel-suite")


# ---------------------------------------------------------------- the link to the host
class Link:
    """Mirror the host's bus into a local folder (listing.json + files) and hand this VM's new files back.
    http: GET /bus, GET /bus/<name>, PUT /bus/<name> on the host's relay, with the VM's token.
    pipe: the host runs one tick through stdin and stdout (`wsl -d ... -- python3 agent.py --link pipe tick`):
          in comes {"listing": [...], "files": {name: base64}}, out goes {"out": {name: base64}, "have": [...]}.
          No shared folder and no network: the host is the only way in or out."""

    def __init__(self, url, token, work, stdin=None):
        self.url, self.token, self.work = url.rstrip("/"), token, work
        self.files = os.path.join(work, "files")
        self.listing = os.path.join(work, "listing.json")
        self.stdin = stdin
        os.makedirs(self.files, exist_ok=True)

    def _req(self, path, data=None, method="GET"):
        r = urllib.request.Request(self.url + path, data=data, method=method,
                                   headers={"Authorization": "Bearer " + self.token})
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.read()

    def down(self):
        if self.url == "pipe":
            msg = json.loads(self.stdin.read() or "{}")
            listing, given = msg.get("listing", {}), msg.get("files", {})
            get = lambda n: base64.b64decode(given[n]) if n in given else None  # noqa: E731
        else:
            listing = json.loads(self._req("/bus"))
            get = lambda n: self._req("/bus/" + n)  # noqa: E731
        have = set(os.listdir(self.files))
        for it in listing.get("files", []):
            m = sb.NAME_RE.fullmatch(it["name"])
            if it["name"] in have or not m:
                continue
            data = get(it["name"])
            if data is None or sb.sha(data)[:12] != m.group(3):
                continue   # not sent, or half-copied: next tick
            with open(os.path.join(self.files, it["name"]), "wb") as f:
                f.write(data)
        tmp = self.listing + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(listing, f)
        os.replace(tmp, self.listing)
        return len(listing)

    def up(self, writer):
        """This VM's own files that the bus doesn't list yet. Only its own: the host refuses anything else."""
        listed = {it["name"] for it in json.load(open(self.listing, encoding="utf-8")).get("files", [])}
        out = {}
        for name in sorted(os.listdir(self.files)):
            m = sb.NAME_RE.fullmatch(name)
            if m and m.group(1) == writer and name not in listed:
                out[name] = open(os.path.join(self.files, name), "rb").read()
        if self.url != "pipe":
            for name, data in out.items():
                self._req("/bus/" + name, data=data, method="PUT")
        return out

    def bus(self):
        return sb.ListingBus(self.listing, self.files)


# ---------------------------------------------------------------- jobs
def probe():
    mem = ""
    try:
        with open("/proc/meminfo") as f:
            mem = "%d MB" % (int(f.readline().split()[1]) // 1024)
    except OSError:
        pass
    osr = ""
    try:
        with open("/etc/os-release") as f:
            osr = dict(line.rstrip().split("=", 1) for line in f if "=" in line).get("PRETTY_NAME", "").strip('"')
    except OSError:
        pass
    return "%s, Linux %s, %d CPUs, %s memory, Python %s" % (osr or platform.platform(), platform.release(),
                                                           os.cpu_count() or 0, mem, platform.python_version())


def kernel_suite():
    t = time.time()
    p = subprocess.run([sys.executable, os.path.join(CODE, "kernel", "test_derpybase_mini.py")],
                       capture_output=True, text=True, timeout=900, cwd=os.path.join(CODE, "kernel"))
    lines = p.stdout.strip().splitlines() or ["no output"]
    fails = [x.strip()[5:].split("  -- ")[0] for x in lines if x.strip().startswith("FAIL ")]
    return "kernel witness suite on %s: %s (exit %d, %.0f s)%s" % (
        probe(), lines[-1], p.returncode, time.time() - t, "; failed: " + "; ".join(fails[:5]) if fails else ""), \
        sb.sha((p.stdout + p.stderr).encode())


def run_job(needs):
    job = next((j for j in JOBS if j in (needs or "").split()), None)
    if job == "job:probe":
        out = probe()
        return out, sb.sha(out.encode())
    if job == "job:kernel-suite":
        return kernel_suite()
    return None


# ---------------------------------------------------------------- one pass
def tick(link, writer, state, now=None):
    link.down()
    bus = link.bus()
    t = now if now is not None else time.time()
    f = sb.fold(bus.entries())
    ents = sb.current(f)
    me = "member:" + writer
    did = []
    if ents.get(me, {}).get("writer") != "yes":
        return {"writer": writer, "did": ["waiting to be declared"], "out": link.up(writer)}
    box = ents[me].get("box", "")
    mine_vm = ents.get(box, {}).get("vm") or "-"
    pending = set()   # work this VM already wrote about in files the bus doesn't list yet: don't write it twice
    for x in bus.entries():
        if x.get("local") and sb.NAME_RE.fullmatch(x["name"]).group(1) == writer:
            pending |= {r["entity"] for r in sb.decode(x["name"], x["data"])[1]}
    for e in sorted(ents.values(), key=lambda e: e["id"]):   # claim open work that has to run on this VM
        if e["id"] in pending:
            continue
        if e.get("kind") == "work" and e.get("status") == "open" and e.get("needs_box") in (box, mine_vm):
            sb.change(bus, writer, e["id"], [("owner", me), ("status", "claimed")], written_at=sb.utc(t),
                      state_path=state)
            did.append("claimed " + e["id"])
    r = sb.tick(bus, writer, state_path=state, now=t)   # beat if quiet, start settled claims
    did += r["did"]
    ents = sb.current(sb.fold(bus.entries()))
    for e in sorted(ents.values(), key=lambda e: e["id"]):
        if e.get("kind") == "work" and e.get("owner") == me and e.get("status") == "running" and not e.get("result") \
                and e["id"] not in pending:
            res = run_job(e.get("needs"))
            if res:
                sb.change(bus, writer, e["id"], [("result", res[0]), ("receipt", res[1]), ("status", "done")],
                          written_at=sb.utc(t), state_path=state)
                did.append("did " + e["id"])
    return {"writer": writer, "box": box, "did": did, "out": link.up(writer)}


# ---------------------------------------------------------------- install (cloud-init calls this once)
UNIT = """[Unit]
Description=DERPYBase fleet agent tick
[Service]
Type=oneshot
User=derpy
Environment=DERPY_CODE={code}
ExecStart=/usr/bin/python3 {code}/modules/fleet/agent.py --link {link} --token-file /etc/derpy/token --as {writer} --work /var/lib/derpy tick
"""
TIMER = """[Unit]
Description=DERPYBase fleet agent, every minute
[Timer]
OnBootSec=5s
OnUnitInactiveSec=60s
AccuracySec=5s
[Install]
WantedBy=timers.target
"""


def install(link, writer, token):
    os.makedirs("/etc/derpy", exist_ok=True)
    with open("/etc/derpy/token", "w") as f:
        f.write(token)
    subprocess.run(["useradd", "--system", "--create-home", "--shell", "/usr/sbin/nologin", "derpy"], check=False)
    subprocess.run(["chown", "derpy", "/etc/derpy/token"], check=True)
    os.chmod("/etc/derpy/token", 0o400)
    os.makedirs("/var/lib/derpy", exist_ok=True)
    subprocess.run(["chown", "-R", "derpy", "/var/lib/derpy"], check=True)
    with open("/etc/systemd/system/derpy-agent.service", "w") as f:
        f.write(UNIT.format(code=CODE, link=link, writer=writer))
    with open("/etc/systemd/system/derpy-agent.timer", "w") as f:
        f.write(TIMER)
    subprocess.run(["systemctl", "daemon-reload"], check=True)
    subprocess.run(["systemctl", "enable", "--now", "derpy-agent.timer"], check=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description="The fleet agent: a VM's side of the switchboard.")
    ap.add_argument("--link", required=True, help="http://host:port or folder:/path the host shares in")
    ap.add_argument("--token", default="")
    ap.add_argument("--token-file")
    ap.add_argument("--as", dest="writer", required=True)
    ap.add_argument("--work", default=os.path.expanduser("~/.derpy-agent"))
    ap.add_argument("cmd", choices=("tick", "install", "probe"))
    a = ap.parse_args(argv)
    token = a.token or (open(a.token_file).read().strip() if a.token_file else "")
    if a.cmd == "probe":
        print(probe())
    elif a.cmd == "install":
        install(a.link, a.writer, token)
    else:
        link = Link(a.link, token, a.work, stdin=sys.stdin)
        r = tick(link, a.writer, os.path.join(a.work, "cursor.json"))
        r["out"] = {n: base64.b64encode(d).decode() for n, d in r["out"].items()} if a.link == "pipe" else sorted(r["out"])
        r["have"] = sorted(os.listdir(link.files))
        print(json.dumps(r))


if __name__ == "__main__":
    main()
