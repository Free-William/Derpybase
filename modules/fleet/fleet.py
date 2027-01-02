# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The fleet: Linux VMs that a box makes, runs and takes down by itself, kept as rows on the switchboard.

Three kinds of rows, all on the switchboard bus, all through its gates:
  grant   our human's one sign-off per box: who may make VMs there, the id prefix they join under, and the caps
          (VMs at once, CPUs, memory, which providers, an expiry). Only our human writes one.
  vm      a request: any member writer asks for a VM on a host (provider, pinned image, size, how long it may
          live, why). It's held if it doesn't fit the host's grant. The requester can later ask for it stopped
          or gone. The host's grantee reports what the VM is doing (state, the member it joined as, boot time,
          the last error). Desired and observed sit side by side on one entity, each with its own author.
  box + member  each VM joins the bus as a box of its own with a member writer (family `tool`), minted by the
          host's grantee under the grant's prefix. No human declares it, and the grant caps how many can write.

`tick` is the host's whole loop, safe to run every minute from cron or Task Scheduler: fold the bus, mirror it
for the VMs, take in what the VMs wrote (only files whose writer is that VM's own id), then make each VM match
its rows: make, start, stop, or take down, and report back in one batch. A VM past its ttl is taken down.

Providers: `qemu` (Linux hosts; KVM if the host has it, else plain emulation; cloud-init over the relay; the VM's
network reaches only the relay), `wsl` (Windows hosts; `wsl --import` of a pinned Ubuntu root filesystem; no
Windows drives, no Windows programs, and the host passes the bus in and out through one pipe), and `fake` (no VM:
the agent runs as a child process through the same pipe, for tests). `hyperv` and `cloud` are named in the
dictionary and refused as not built yet.

Standard library only, Python 3.9 or later.
"""
import argparse
import base64
import csv
import hashlib
import http.server
import io
import json
import os
import secrets
import shutil
import signal
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "modules", "switchboard"))
import shlex
import switchboard as sb  # noqa: E402

BUILT = ("qemu", "wsl", "fake")
BOOT_TIMEOUT = 20 * 60   # seconds from making a VM to its first beat before the host calls it failed
CODE_FILES = ["modules/switchboard/switchboard.py", "modules/switchboard/pack/app.csv",
              "modules/switchboard/pack/dictionary.csv", "modules/switchboard/pack/rules.csv",
              "modules/switchboard/pack/computed.csv", "modules/switchboard/pack/views.csv",
              "modules/switchboard/pack/actions.csv", "modules/switchboard/genesis/columns.csv",
              "modules/switchboard/genesis/boxes.csv", "modules/switchboard/genesis/homes.csv",
              "modules/switchboard/genesis/folded.csv", "modules/switchboard/genesis/personas.csv",
              "modules/switchboard/genesis/residents.csv", "modules/switchboard/genesis/members.csv",
              "semantic-layer/rowkit/rowkit.py", "semantic-layer/rowkit/types.csv",
              "kernel/derpybase_mini.py", "kernel/test_derpybase_mini.py", "kernel/derpybase_cli.py",
              "kernel/durability.py", "kernel/examples/dictionary.csv", "kernel/examples/customers.csv",
              "apps/rowapp/rowapp.py",
              "modules/fleet/agent.py"] + sorted(   # every rule file the kernel keeps as rows, so a new one travels too
    "kernel/rows/" + n for n in os.listdir(os.path.join(ROOT, "kernel", "rows")) if n.endswith(".csv"))


def images():
    with open(os.path.join(HERE, "images.csv"), newline="", encoding="utf-8") as f:
        return {(r["key"], r["provider"]): r for r in csv.DictReader(f)}


def code_tar():
    """The files a VM needs to join the bus, as one tar. Fixed names and order, so its hash is stable."""
    import gzip
    buf = io.BytesIO()
    # gzip's own header carries a time too: pin it, or two calls a second apart hash differently
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as z, \
            tarfile.open(fileobj=z, mode="w", format=tarfile.USTAR_FORMAT) as t:
        for rel in CODE_FILES:
            data = open(os.path.join(ROOT, rel), "rb").read()
            info = tarfile.TarInfo(rel)
            info.size, info.mtime, info.mode = len(data), 0, 0o644
            t.addfile(info, io.BytesIO(data))
    return buf.getvalue()


# ---------------------------------------------------------------- rows
def grant_rows(box, grantee, prefix, max_vms, max_cpus, max_mem_mb, providers, home, expires="", budget=0):
    g = "grant:vms/" + box.split(":", 1)[1]
    rows = [(g, "kind", "grant"), (g, "may", "run-vms"), (g, "box", box), (g, "grantee", grantee),
            (g, "prefix", prefix), (g, "max_vms", str(max_vms)), (g, "max_cpus", str(max_cpus)),
            (g, "max_mem_mb", str(max_mem_mb)), (g, "providers", providers), (g, "home", home),
            (g, "budget_usd_month", str(budget))]
    if expires:
        rows.append((g, "expires", expires))
    return [r + ("supplied",) for r in rows]


def ask_rows(writer, name, host, provider, image, cpus, mem_mb, ttl_hours=0, purpose=""):
    e = "vm:%s/%s" % (writer, name)
    rows = [(e, "kind", "vm"), (e, "name", name), (e, "host", host), (e, "provider", provider), (e, "image", image),
            (e, "cpus", str(cpus)), (e, "mem_mb", str(mem_mb)), (e, "want", "running"),
            (e, "requested_by", "member:" + writer)]
    if ttl_hours:
        rows.append((e, "ttl_hours", str(ttl_hours)))
    if purpose:
        rows.append((e, "purpose", purpose))
    return [r + ("supplied",) for r in rows]


def grant(bus, writer, state_path=None, written_at=None, **kw):
    return sb.publish(bus, writer, grant_rows(**kw), state_path=state_path, written_at=written_at)[0]


def ask(bus, writer, name, host, provider="wsl", image="ubuntu-24.04", cpus=2, mem_mb=2048, ttl_hours=0,
        purpose="", state_path=None, written_at=None):
    return sb.publish(bus, writer, ask_rows(writer, name, host, provider, image, cpus, mem_mb, ttl_hours, purpose),
                      state_path=state_path, written_at=written_at)[0]


def want(bus, writer, vm, value, state_path=None, written_at=None):
    return sb.publish(bus, writer, [(vm, "want", value, "supplied")], state_path=state_path,
                      written_at=written_at)[0]


# ---------------------------------------------------------------- the link: how a VM sees the bus
class Mirror:
    """The host's copy of the bus for its VMs (listing + files), and the door they write back through."""

    def __init__(self, home, allowed=None):
        self.allowed = allowed
        self.dir = os.path.join(home, "link")
        self.files = os.path.join(self.dir, "files")
        os.makedirs(self.files, exist_ok=True)
        self.lock = threading.Lock()

    def update(self, entries, now=None):
        listing = []
        for e in entries:
            if e.get("local") or e["data"] is None or not sb.NAME_RE.fullmatch(e["name"]):
                continue
            p = os.path.join(self.files, e["name"])
            if not os.path.exists(p):
                with open(p + ".part", "wb") as f:
                    f.write(e["data"])
                os.replace(p + ".part", p)
            listing.append({"name": e["name"], "createdTime": iso_ms(e["at"]), "id": e["id"]})   # id: the bus's
            # own order, for files that share a millisecond (a VM must fold to the same store as its host)
        with self.lock:
            self.listing = listing
            self.now = iso_ms(now if now is not None else time.time())
            with open(os.path.join(self.dir, "listing.json"), "w", encoding="utf-8") as f:
                json.dump({"files": listing, "now": self.now}, f)
        return listing

    def current(self):
        with self.lock:
            if not hasattr(self, "listing"):
                p = os.path.join(self.dir, "listing.json")
                d = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
                self.listing, self.now = d.get("files", []), d.get("now", "")
            return {"files": list(self.listing), "now": self.now}

    def read(self, name):
        if not sb.NAME_RE.fullmatch(name):
            return None
        p = os.path.join(self.files, name)
        return open(p, "rb").read() if os.path.exists(p) else None

    def outbox(self, member):
        d = os.path.join(self.dir, "outbox", member)
        os.makedirs(d, exist_ok=True)
        return d

    def drop(self, member, name, data):
        """A VM hands in a file. Only its own writer id gets in; the fold checks everything else."""
        if len(data) > sb.BATCH_MAX:
            return "batch too large"
        if self.allowed and not self.allowed(member):
            return "inactive member"
        m = sb.NAME_RE.fullmatch(name)
        if not m:
            return "not a batch file name"
        if m.group(1) != member:
            return "%s can only hand in its own files, not %s's" % (member, m.group(1))
        if sb.sha(data)[:12] != m.group(3):
            return "the file doesn't match its name"
        p = os.path.join(self.outbox(member), name)
        if not os.path.exists(p):
            with open(p + ".part", "wb") as f:
                f.write(data)
            os.replace(p + ".part", p)
        return None


def iso_ms(at):
    return "%s.%03dZ" % (sb.utc(at)[:-1], int(round((at - int(at)) * 1000)) % 1000)


class Relay(http.server.ThreadingHTTPServer):
    """The VMs' only door (QEMU): cloud-init's seed, the code, and the bus. Listens on the host's loopback; a VM
    reaches it through QEMU's guest forward, and nothing else on the network."""
    daemon_threads = True

    def __init__(self, host, port=0):
        self.fleet = host
        super().__init__(("127.0.0.1", port), RelayHandler)


class RelayHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body=b"", ctype="application/octet-stream"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _member(self):
        auth = self.headers.get_all("Authorization", [])
        if len(auth) != 1 or not auth[0].startswith("Bearer "):
            return None
        tok = auth[0][7:]
        return self.server.fleet.member_for(tok) if tok.isascii() and not any(c.isspace() for c in tok) else None

    def do_GET(self):
        h, parts = self.server.fleet, self.path.strip("/").split("/")
        if parts[0] == "seed" and len(parts) == 3:
            seed = h.seed(parts[1])
            if seed is None or parts[2] not in seed:
                return self._send(404)
            return self._send(200, seed[parts[2]].encode(), "text/plain")
        if parts == ["code.tar.gz"] and len(self.headers.get_all("X-Token", [])) == 1 and h.member_for(self.headers.get("X-Token", "")):
            return self._send(200, code_tar())
        if not self._member():
            return self._send(403)
        if parts == ["bus"]:
            return self._send(200, json.dumps(h.mirror.current()).encode(), "application/json")
        if parts[0] == "bus" and len(parts) == 2:
            data = h.mirror.read(parts[1])
            return self._send(200, data) if data is not None else self._send(404)
        self._send(404)

    def do_PUT(self):
        member = self._member()
        parts = self.path.strip("/").split("/")
        if not member or parts[0] != "bus" or len(parts) != 2:
            return self._send(403)
        sizes = self.headers.get_all("Content-Length", [])
        if len(sizes) != 1 or "Transfer-Encoding" in self.headers:
            return self._send(400)
        size = sizes[0]
        if not size.isascii() or not size.isdecimal():
            return self._send(400)
        if len(size) > 12:
            return self._send(413)
        n = int(size)
        if n > sb.BATCH_MAX:
            return self._send(413)
        body = self.rfile.read(n)
        if len(body) != n:
            return self._send(400)
        why = self.server.fleet.mirror.drop(member, parts[1], body)
        self._send(400 if why else 200, (why or "ok").encode(), "text/plain")


# ---------------------------------------------------------------- providers
def bridge_command(port):
    args = [sys.executable, os.path.abspath(__file__), "bridge", str(int(port))]
    command = subprocess.list2cmdline(args) if os.name == "nt" else shlex.join(args)
    return command.replace(",", ",,")


class Provider:
    name = ""

    def __init__(self, home):
        self.home = home

    def vmdir(self, member):
        return os.path.join(self.home, "vms", member)

    def fetch_image(self, key):
        img = images().get((key, self.name))
        if not img:
            raise RuntimeError("no pinned %s image called %s in images.csv" % (self.name, key))
        if not img["url"]:
            return None, img
        d = os.path.join(self.home, "images")
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, os.path.basename(img["url"]))
        if os.path.exists(path):                 # a cached image is checked every time too (AG-P1-13b, audit3)
            h = hashlib.sha256()
            with open(path, "rb") as f:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    h.update(chunk)
            if h.hexdigest() != img["sha256"]:
                os.remove(path)
                raise RuntimeError("the cached %s image's SHA-256 is %s, not the pinned %s: refused and removed "
                                   "(the next try downloads it again)" % (key, h.hexdigest(), img["sha256"]))
        if not os.path.exists(path):
            tmp = path + ".part"
            h = hashlib.sha256()
            with urllib.request.urlopen(img["url"], timeout=120) as r, open(tmp, "wb") as f:
                for chunk in iter(lambda: r.read(1 << 20), b""):
                    h.update(chunk)
                    f.write(chunk)
            if h.hexdigest() != img["sha256"]:
                os.remove(tmp)
                raise RuntimeError("the %s image's SHA-256 is %s, not the pinned %s: refused"
                                   % (key, h.hexdigest(), img["sha256"]))
            os.replace(tmp, path)
        return path, img

    def visit(self, member, mirror, have):   # a pipe provider runs the VM's tick from here; others don't
        return None


class PipeProvider(Provider):
    """The agent runs one tick per host tick, through stdin and stdout. `fake` runs it as a child process."""
    name = "fake"

    def command(self, member, token):
        return [sys.executable, os.path.join(HERE, "agent.py"), "--link", "pipe", "--as", member,
                "--work", os.path.join(self.vmdir(member), "work"), "tick"]

    def create(self, member, token, vm, relay_url):
        self.fetch_image(vm.get("image") or "local")
        os.makedirs(self.vmdir(member), exist_ok=True)
        self._save(member, {"token": token, "on": True})

    def _meta(self, member):
        p = os.path.join(self.vmdir(member), "vm.json")
        return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None

    def _save(self, member, meta):
        with open(os.path.join(self.vmdir(member), "vm.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f)

    def status(self, member):
        m = self._meta(member)
        return "absent" if m is None else ("running" if m.get("on") else "stopped")

    def start(self, member):
        m = self._meta(member)
        m["on"] = True
        self._save(member, m)

    def stop(self, member):
        m = self._meta(member)
        m["on"] = False
        self._save(member, m)

    def destroy(self, member):
        shutil.rmtree(self.vmdir(member), ignore_errors=True)

    def visit(self, member, mirror, have):
        if self.status(member) != "running":
            return None
        listing = mirror.current()
        files = {}
        for item in listing["files"]:
            name = item["name"]
            if name not in have:
                data = mirror.read(name)
                if data is not None:
                    files[name] = base64.b64encode(data).decode()
        msg = {"listing": listing, "files": files}
        p = subprocess.run(self.command(member, self._meta(member)["token"]), input=json.dumps(msg),
                           capture_output=True, text=True, timeout=1800)
        if p.returncode != 0:
            raise RuntimeError("the agent stopped: " + (p.stderr.strip().splitlines() or ["no output"])[-1])
        out = json.loads(p.stdout.strip().splitlines()[-1])
        for name, b64 in out.get("out", {}).items():
            mirror.drop(member, name, base64.b64decode(b64))
        return out


class WslProvider(PipeProvider):
    """Windows: `wsl --import` a pinned Ubuntu root filesystem as its own distro, lock it down, copy the code in.
    The distro sees no Windows drive and can't start Windows programs; the host is its only way to the bus."""
    name = "wsl"
    WSL_CONF = ("[automount]\nenabled=false\nmountFsTab=false\n[interop]\nenabled=false\nappendWindowsPath=false\n"
                "[user]\ndefault=derpy\n")

    def distro(self, member):
        return "derpy-" + member

    def wsl(self, *args, input_=None, check=True, text=True):
        p = subprocess.run(["wsl.exe"] + list(args), input=input_, capture_output=True, text=text, timeout=1800)
        if check and p.returncode != 0:
            err = p.stderr if text else p.stderr.decode("utf-8", "replace")
            raise RuntimeError("wsl %s: %s" % (" ".join(args[:3]), err.replace("\x00", "").strip()[-300:]))
        return p

    def command(self, member, token):
        return ["wsl.exe", "-d", self.distro(member), "-u", "derpy", "--", "env", "DERPY_CODE=/opt/derpy",
                "python3", "/opt/derpy/modules/fleet/agent.py", "--link", "pipe", "--as", member,
                "--work", "/home/derpy/agent", "tick"]

    def create(self, member, token, vm, relay_url):
        tar, _img = self.fetch_image(vm.get("image") or "ubuntu-24.04")
        os.makedirs(self.vmdir(member), exist_ok=True)
        version = os.environ.get("DERPY_WSL_VERSION", "2")
        self.wsl("--import", self.distro(member), os.path.join(self.vmdir(member), "disk"), tar, "--version", version)
        root = ["-d", self.distro(member), "-u", "root", "--"]
        self.wsl(*root, "sh", "-c", "id derpy >/dev/null 2>&1 || useradd --create-home --shell /bin/bash derpy")
        self.wsl(*root, "sh", "-c", "cat > /etc/wsl.conf", input_=self.WSL_CONF)
        self.wsl(*root, "sh", "-c", "mkdir -p /opt/derpy && tar -xzf - -C /opt/derpy && chmod -R a+rX /opt/derpy",
                 input_=code_tar(), text=False)
        self.wsl("--terminate", self.distro(member), check=False)   # wsl.conf takes effect on the next start
        self._save(member, {"token": token, "on": True})

    def status(self, member):
        p = self.wsl("--list", "--quiet", check=False)
        names = p.stdout.replace("\x00", "").split()
        if self.distro(member) not in names:
            return "absent"
        return super().status(member) if self._meta(member) else "stopped"

    def stop(self, member):
        super().stop(member)
        self.wsl("--terminate", self.distro(member), check=False)

    def destroy(self, member):
        self.wsl("--unregister", self.distro(member), check=False)
        super().destroy(member)


class QemuProvider(Provider):
    """Linux: a copy-on-write disk over a pinned cloud image, booted headless. cloud-init reads its seed from the
    relay (no ISO tools needed), and the VM's network is QEMU's restricted user net: the relay, nothing else."""
    name = "qemu"
    GUEST = "10.0.2.100:8080"

    def create(self, member, token, vm, relay_url):
        base, _img = self.fetch_image(vm.get("image") or "ubuntu-24.04")
        d = self.vmdir(member)
        os.makedirs(d, exist_ok=True)
        disk = os.path.join(d, "disk.qcow2")
        subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", "-b", os.path.abspath(base), "-F", "qcow2",
                        disk, "8G"], check=True)
        with open(os.path.join(d, "vm.json"), "w", encoding="utf-8") as f:
            json.dump({"token": token, "cpus": int(vm.get("cpus") or 1), "mem_mb": int(vm.get("mem_mb") or 1024),
                       "relay": relay_url}, f)
        self.start(member)

    def _pid(self, member):
        p = os.path.join(self.vmdir(member), "qemu.pid")
        try:
            pid = int(open(p).read().strip())
            os.kill(pid, 0)
            return pid
        except (OSError, ValueError):
            return None

    def status(self, member):
        if not os.path.exists(os.path.join(self.vmdir(member), "disk.qcow2")):
            return "absent"
        return "running" if self._pid(member) else "stopped"

    def start(self, member):
        d = self.vmdir(member)
        meta = json.load(open(os.path.join(d, "vm.json"), encoding="utf-8"))
        port = meta["relay"].rsplit(":", 1)[1]
        kvm = os.access("/dev/kvm", os.W_OK)
        cmd = ["qemu-system-x86_64", "-accel", "kvm" if kvm else "tcg", "-cpu", "host" if kvm else "max",
               "-smp", str(meta["cpus"]), "-m", str(meta["mem_mb"]), "-display", "none", "-monitor", "none",
               "-drive", "file=%s,if=virtio" % os.path.join(d, "disk.qcow2").replace(",", ",,"),
               "-netdev", "user,id=n0,restrict=on,guestfwd=tcp:%s-cmd:%s" % (
                   self.GUEST, bridge_command(port)),
               "-device", "virtio-net-pci,netdev=n0",
               "-smbios", "type=1,serial=ds=nocloud;s=http://%s/seed/%s/" % (self.GUEST, meta["token"]),
               "-serial", "file:" + os.path.join(d, "serial.log"), "-pidfile", os.path.join(d, "qemu.pid"),
               "-daemonize"]
        subprocess.run(cmd, check=True, capture_output=True)

    def stop(self, member):
        pid = self._pid(member)
        if pid:
            os.kill(pid, signal.SIGTERM)
            for _ in range(50):
                if not self._pid(member):
                    break
                time.sleep(0.1)

    def destroy(self, member):
        self.stop(member)
        shutil.rmtree(self.vmdir(member), ignore_errors=True)


PROVIDERS = {"fake": PipeProvider, "wsl": WslProvider, "qemu": QemuProvider}

USER_DATA = """#cloud-config
ssh_pwauth: false
disable_root: true
runcmd:
  - [systemctl, disable, --now, ssh.socket, ssh.service]
  - [sh, -c, "mkdir -p /opt/derpy && python3 -c \\"import urllib.request as u;r=u.Request('http://{guest}/code.tar.gz',headers={{'X-Token':'{token}'}});open('/opt/derpy/code.tgz','wb').write(u.urlopen(r).read())\\" && tar -xzf /opt/derpy/code.tgz -C /opt/derpy && chmod -R a+rX /opt/derpy"]
  - [env, DERPY_CODE=/opt/derpy, python3, /opt/derpy/modules/fleet/agent.py, --link, "http://{guest}", --token, "{token}", --as, "{member}", install]
"""


# ---------------------------------------------------------------- the host
class Host:
    def __init__(self, bus, writer, home, providers=None, relay_url=""):
        self.bus, self.writer, self.home = bus, writer, home
        os.makedirs(home, exist_ok=True)
        self.state_path = os.path.join(home, "cursor.json")
        self.mirror = Mirror(home, self.allowed)
        self.providers = providers or {}
        self.relay_url = relay_url
        self.token_lock = threading.RLock()
        self.secrets_path = os.path.join(home, "tokens.json")

    def provider(self, name):
        if name not in self.providers:
            self.providers[name] = PROVIDERS[name](self.home)
        return self.providers[name]

    # tokens: one per VM, never on the bus
    def _tokens(self):
        with self.token_lock:
            try:
                with open(self.secrets_path, encoding="utf-8") as stream:
                    return json.load(stream)
            except FileNotFoundError:
                return {}

    def _save_tokens(self, tokens):
        import tempfile
        with self.token_lock:
            stream = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.home, delete=False)
            try:
                with stream:
                    json.dump(tokens, stream)
                os.replace(stream.name, self.secrets_path)
            except BaseException:
                try:
                    os.unlink(stream.name)
                except FileNotFoundError:
                    pass
                raise

    def token_for(self, member):
        with self.token_lock:
            if not self.allowed(member):
                raise ValueError("inactive member")
            tokens = self._tokens()
            if member not in tokens:
                tokens[member] = secrets.token_urlsafe(24)
                self._save_tokens(tokens)
            return tokens[member]

    def prune_tokens(self, ents):
        with self.token_lock:
            tokens = self._tokens()
            live = {m: t for m, t in tokens.items() if self.allowed(m, ents)}
            if live != tokens:
                self._save_tokens(live)

    def allowed(self, member, ents=None):
        if ents is None:
            f = sb.fold(self.bus.entries())
            try:
                ents = sb.current(f)
            finally:
                f.conn.close()
        mid = "member:" + member
        row = ents.get(mid, {})
        if row.get("kind") != "member" or row.get("writer") != "yes":
            return False
        hosts = {g["box"] for g in sb.grants(ents, grantee="member:" + self.writer)}
        return any(sb.vm_active(e) and e.get("host") in hosts and e.get("as_member") == mid
                   for e in ents.values())

    def member_for(self, token):
        return next((m for m, t in self._tokens().items() if token and token.isascii() and secrets.compare_digest(t, token) and self.allowed(m)), None)

    def seed(self, token):
        member = self.member_for(token)
        if not member:
            return None
        return {"meta-data": "instance-id: %s\nlocal-hostname: %s\n" % (member, member),
                "user-data": USER_DATA.format(guest=QemuProvider.GUEST, token=token, member=member),
                "vendor-data": "", "network-config": ""}

    def take_in(self, ents):
        """Put on the bus what this host's VMs handed in. A file that's already there is let go."""
        on_bus = {e["name"] for e in self.bus.entries()}
        took = []
        for e in ents.values():
            m = e.get("as_member", "").split(":", 1)[-1]
            if not m or not self.allowed(m, ents):
                continue
            d = self.mirror.outbox(m)
            for name in sorted(os.listdir(d)):
                match = sb.NAME_RE.fullmatch(name)
                if not match or match.group(1) != m:
                    continue
                p = os.path.join(d, name)
                if os.path.islink(p) or not os.path.isfile(p):
                    continue
                if name not in on_bus:
                    with open(p, "rb") as stream:
                        data = stream.read(sb.BATCH_MAX + 1)
                    if len(data) > sb.BATCH_MAX or sb.sha(data)[:12] != match.group(3) or not self.allowed(m):
                        continue
                    self.bus.write(name, data)
                    took.append(name)
                os.remove(p)
        return took

    def tick(self, now=None):
        t = now if now is not None else time.time()
        f = sb.fold(self.bus.entries())
        ents = sb.current(f)
        self.prune_tokens(ents)
        me = "member:" + self.writer
        mine = {g["box"]: g for g in sb.grants(ents, grantee=me)}
        report = {"writer": self.writer, "took": [], "did": [], "errors": []}
        self.mirror.update(self.bus.entries(), getattr(self.bus, "clock", time.time)())
        vms = [e for e in ents.values() if e.get("kind") == "vm" and e.get("host") in mine]
        for e in sorted(vms, key=lambda e: e["id"]):   # pipe VMs run their tick from here
            m = e.get("as_member", "").split(":", 1)[-1]
            if m and self.allowed(m, ents) and e.get("provider") in BUILT:
                try:
                    have = set(self._have(m))
                    out = self.provider(e["provider"]).visit(m, self.mirror, have)
                    if out:
                        self._have(m, out.get("have", []))
                except Exception as err:   # noqa: BLE001 - reported on the VM's row below
                    report["errors"].append((e["id"], str(err)))
        report["took"] = self.take_in(ents)
        if report["took"]:
            f = sb.fold(self.bus.entries())
            ents = sb.current(f)
        rows = []
        live_grants = {g["box"]: g for g in sb.grants(ents, grantee=me, at=f.now)}
        minted = sorted(int(x["id"][len("member:" + g["prefix"]):]) for x in ents.values() if x.get("kind") == "member"
                        for g in mine.values() if x["id"].startswith("member:" + g["prefix"])
                        and x["id"][len("member:" + g["prefix"]):].isdigit())
        nxt = (minted[-1] if minted else 0) + 1
        errors = dict(report["errors"])
        for e in sorted((x for x in ents.values() if x.get("kind") == "vm" and x.get("host") in mine),
                        key=lambda x: (x["_since"]["kind"], x["id"])):   # first asked, first numbered
            vid, g = e["id"], mine[e["host"]]
            prov, state = e.get("provider", ""), e.get("state", "")
            member = e.get("as_member", "").split(":", 1)[-1]
            asked = sb.parse_time(e["_since"]["kind"])
            wish = e.get("want", "running")
            if e.get("ttl_hours") and t - asked > float(e["ttl_hours"]) * 3600:
                wish = "gone"
            set_ = lambda attr, val: rows.append((vid, attr, val, "observed")) \
                if e.get(attr) != val else None  # noqa: E731
            if state in ("gone", "failed"):
                if member and prov in BUILT and self.provider(prov).status(member) != "absent":
                    self.provider(prov).destroy(member)
                    report["did"].append("cleaned up " + vid)
                continue
            if prov not in BUILT:
                set_("state", "failed")
                set_("last_error", "the %s provider isn't built yet" % prov)
                continue
            p = self.provider(prov)
            published = False
            try:
                seen = p.status(member) if member else "absent"
                if wish == "gone":
                    if seen != "absent":
                        p.destroy(member)
                    set_("state", "gone")
                    set_("seen", sb.utc(t))
                    if member and ents.get("member:" + member, {}).get("writer") == "yes":
                        rows.append(("member:" + member, "writer", "no", "observed"))
                    report["did"].append("took down " + vid)
                elif not member:
                    if e["host"] not in live_grants:
                        continue   # an expired grant mints nothing new; the request waits for a fresh one
                    member = "%s%d" % (g["prefix"], nxt)
                    nxt += 1
                    rows += mint_rows(member, g, e, sb.utc(f.now)[:10])
                    rows += [(vid, "as_member", "member:" + member, "observed"), (vid, "state", "making", "observed"),
                             (vid, "seen", sb.utc(t), "observed")]
                    sb.publish(self.bus, self.writer, rows, state_path=self.state_path, written_at=sb.utc(t))
                    rows = []
                    published = True
                    p.create(member, self.token_for(member), e, self.relay_url)
                    report["did"].append("made %s as %s" % (vid, member))
                elif wish == "stopped":
                    if seen == "running":
                        p.stop(member)
                    set_("state", "stopped")
                elif seen == "absent":
                    if state == "making" and t - asked < BOOT_TIMEOUT:
                        continue
                    raise RuntimeError("the VM is gone from %s; ask for a new one" % e["host"])
                else:
                    if seen == "stopped":
                        p.start(member)
                        report["did"].append("started " + vid)
                    beat = ents.get("beat:" + member, {}).get("_since", {}).get("pulse")
                    if beat:
                        set_("state", "running")
                        if not e.get("boot_seconds"):
                            set_("boot_seconds", str(max(0, int(sb.parse_time(beat) - asked))))
                    elif state == "making" and t - asked > BOOT_TIMEOUT:
                        raise RuntimeError("no beat %d minutes after it was made" % (BOOT_TIMEOUT // 60))
                    elif state != "making":
                        set_("state", "making")
                if vid in errors:
                    set_("last_error", errors[vid])
            except Exception as err:   # noqa: BLE001 - every failure lands on the VM's own row
                set_("state", "failed")
                set_("last_error", str(err)[:300])
                set_("seen", sb.utc(t))
                if published or (member and ents.get("member:" + member, {}).get("writer") == "yes"):
                    rows.append(("member:" + member, "writer", "no", "observed"))
                report["errors"].append((vid, str(err)))
        if rows:
            sb.publish(self.bus, self.writer, rows, state_path=self.state_path, written_at=sb.utc(t))
        if rows:
            self.prune_tokens(sb.current(sb.fold(self.bus.entries())))
        # the host is a box on the bus like any other: it beats when quiet, or at once when a claim waits on it
        report["did"] += sb.tick(self.bus, self.writer, state_path=self.state_path, now=t)["did"]
        self.mirror.update(self.bus.entries(), getattr(self.bus, "clock", time.time)())
        return report

    def _have(self, member, names=None):
        p = os.path.join(self.provider("fake").vmdir(member), "have.json")
        if names is None:
            return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(names, f)


def mint_rows(member, g, vm, today):
    b, m = "box:" + member, "member:" + member
    img = images().get((vm.get("image", ""), vm.get("provider", "")), {})
    return [(b, "kind", "box", "observed"), (b, "name", "%s (a %s VM on %s)" % (vm.get("name", member),
                                                                             vm.get("provider"), g["box"]), "observed"),
            (b, "os", img.get("os") or vm.get("image", ""), "observed"),
            (b, "can", "%s CPUs, %s MB; asked for by %s" % (vm.get("cpus"), vm.get("mem_mb"),
                                                          vm.get("requested_by", "").split(":", 1)[-1]), "observed"),
        ] + ([(b, "vm", vm["id"], "observed")] if vm.get("id") else []) + [
            (m, "kind", "member", "observed"), (m, "name", "VM " + vm.get("name", member), "observed"),
            (m, "family", "tool", "observed"), (m, "box", b, "observed"), (m, "home", g.get("home", ""), "observed"),
            (m, "joined", today, "observed"), (m, "role", vm.get("purpose") or "a Linux box for the team", "observed"),
            (m, "writer", "yes", "observed")]


# ---------------------------------------------------------------- command line
def bridge(port):
    """QEMU starts this once per connection the VM opens to the relay's guest address (guestfwd ... cmd:), and it
    joins the VM's stdin and stdout to the relay on the host's loopback. A plain tcp: guestfwd opens one connection
    when QEMU starts and never another, so the relay would answer the VM's first request and nothing after."""
    import socket
    s = socket.create_connection(("127.0.0.1", int(port)))

    def pump_in():
        while True:
            b = os.read(0, 65536)
            if not b:
                s.shutdown(socket.SHUT_WR)
                return
            s.sendall(b)
    threading.Thread(target=pump_in, daemon=True).start()
    while True:
        b = s.recv(65536)
        if not b:
            return
        os.write(1, b)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["bridge"]:
        return bridge(argv[1])
    ap = argparse.ArgumentParser(description="The fleet: Linux VMs as rows on the switchboard.")
    ap.add_argument("--bus", required=True)
    ap.add_argument("--listing", help="a Drive listing (JSON); omit for a local bus")
    ap.add_argument("--as", dest="writer", required=True)
    ap.add_argument("--state", help="your cursor file (for grant, ask and want)")
    ap.add_argument("--home", default=os.path.expanduser("~/.derpybase/fleet"), help="where the host keeps disks")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("grant", help="our human's sign-off: let a box make VMs, within caps")
    g.add_argument("--box", required=True)
    g.add_argument("--grantee", required=True, help="the member that runs the host, e.g. member:beast-claude")
    g.add_argument("--prefix", required=True, help="every VM joins as <prefix><n>, e.g. vm-beast-")
    g.add_argument("--max-vms", type=int, default=3)
    g.add_argument("--max-cpus", type=int, default=6)
    g.add_argument("--max-mem-mb", type=int, default=12288)
    g.add_argument("--providers", default="wsl")
    g.add_argument("--home-community", default="community:workshop")
    g.add_argument("--expires", default="")
    a_ = sub.add_parser("ask", help="ask for a VM")
    a_.add_argument("name")
    a_.add_argument("--host", required=True)
    a_.add_argument("--provider", default="wsl", choices=("wsl", "qemu", "hyperv", "cloud", "fake"))
    a_.add_argument("--image", default="ubuntu-24.04")
    a_.add_argument("--cpus", type=int, default=2)
    a_.add_argument("--mem-mb", type=int, default=2048)
    a_.add_argument("--ttl-hours", type=int, default=0)
    a_.add_argument("--purpose", default="")
    w = sub.add_parser("want", help="ask for a VM to be running, stopped or gone")
    w.add_argument("vm")
    w.add_argument("value", choices=("running", "stopped", "gone"))
    sub.add_parser("tick", help="one pass of the host's loop")
    h = sub.add_parser("host", help="run the relay and tick forever (Linux hosts with QEMU VMs)")
    h.add_argument("--every", type=int, default=60)
    h.add_argument("--port", type=int, default=0)
    a = ap.parse_args(argv)
    bus = sb.ListingBus(a.listing, a.bus) if a.listing else sb.FolderBus(a.bus)
    if a.cmd == "grant":
        print(grant(bus, a.writer, a.state, box=a.box, grantee=a.grantee, prefix=a.prefix, max_vms=a.max_vms,
                    max_cpus=a.max_cpus, max_mem_mb=a.max_mem_mb, providers=a.providers, home=a.home_community,
                    expires=a.expires))
    elif a.cmd == "ask":
        print(ask(bus, a.writer, a.name, a.host, a.provider, a.image, a.cpus, a.mem_mb, a.ttl_hours, a.purpose,
                  a.state))
    elif a.cmd == "want":
        print(want(bus, a.writer, a.vm, a.value, a.state))
    elif a.cmd == "tick":
        print(json.dumps(Host(bus, a.writer, a.home).tick(), indent=1))
    elif a.cmd == "host":
        host = Host(bus, a.writer, a.home)
        saved = os.path.join(a.home, "relay.json")   # the same port after a restart, so running VMs keep their door
        port = a.port or (json.load(open(saved, encoding="utf-8")).get("port", 0) if os.path.exists(saved) else 0)
        relay = Relay(host, port)
        with open(saved, "w", encoding="utf-8") as fh:
            json.dump({"port": relay.server_address[1]}, fh)
        host.relay_url = "http://127.0.0.1:%d" % relay.server_address[1]
        threading.Thread(target=relay.serve_forever, daemon=True).start()
        print("relay on " + host.relay_url, flush=True)
        while True:
            try:
                print(json.dumps(host.tick()), flush=True)
            except Exception as err:   # noqa: BLE001 - a host keeps going; the next pass retries
                print(json.dumps({"error": str(err)}), flush=True)
            time.sleep(a.every)


if __name__ == "__main__":
    main()
