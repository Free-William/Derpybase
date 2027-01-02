# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Derpy in a box: your whole DERPYBase inside a Linux VM of its own, on your Mac or Linux computer.

  python3 modules/fleet/box.py up        # make the box (first time) or start it, then open Derpy Home
  python3 modules/fleet/box.py url       # print Derpy Home's address
  python3 modules/fleet/box.py stop      # shut the box down; everything in it stays
  python3 modules/fleet/box.py status
  python3 modules/fleet/box.py down --yes   # delete the box and everything in it
(Windows: modules\\fleet\\windows\\derpy-box.ps1, which does the same with WSL.)

Why a box: what you install for Derpy (Postgres, data tools, a local model, anything you try) goes inside the VM,
not onto your computer. Derpy Home opens in your own browser as usual, at http://127.0.0.1:8765, and only your
computer can reach it. Your files go in and out through Home (upload, and download your exports).

What you might be asked to do, and nothing else:
  - install QEMU once if it isn't there (Linux: your package manager; Mac: Homebrew), since it needs your
    password or your package manager;
  - on Linux, join the `kvm` group once so the box runs at full speed (it still runs without, just slowly).
The script checks for each, says the exact line, and stops; run it again afterwards.

Inside, the box runs DERPYBase's own installer (`installer/install.sh --yes`), from this copy of the repository.
If the box can't reach the internet, it still starts Derpy Home with the VM's own Python: Home is standard
library only, and the add-ons wait until it can. Standard library only on your side too, Python 3.9 or later.
"""
import argparse
import csv
import hashlib
import io
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import fleet  # noqa: E402

BOX = os.path.expanduser(os.environ.get("DERPY_BOX_HOME", "~/.derpybase-box"))
GUEST = fleet.QemuProvider.GUEST
SKIP = {".git", "__pycache__", "node_modules", "out", ".pytest_cache"}


def say(msg):
    print("  box: " + msg, flush=True)


# ---------------------------------------------------------------- what this computer needs
def arch():
    m = platform.machine().lower()
    return "arm64" if m in ("arm64", "aarch64") else "amd64"


def qemu_binary():
    return "qemu-system-aarch64" if arch() == "arm64" else "qemu-system-x86_64"


def needs():
    """The steps only the person can take, as (why, the exact line). Empty when the box can go."""
    out = []
    mac = sys.platform == "darwin"
    if not shutil.which(qemu_binary()) or not shutil.which("qemu-img"):
        if mac:
            out.append(("QEMU runs the box, and Homebrew installs it", "brew install qemu"))
        elif shutil.which("apt-get"):
            pkg = "qemu-system-arm qemu-efi-aarch64" if arch() == "arm64" else "qemu-system-x86"
            out.append(("QEMU runs the box, and installing it needs your password",
                        "sudo apt-get install -y %s qemu-utils" % pkg))
        elif shutil.which("dnf"):
            out.append(("QEMU runs the box, and installing it needs your password", "sudo dnf install -y qemu-kvm qemu-img"))
        else:
            out.append(("QEMU runs the box", "install QEMU with your package manager"))
    if mac and arch() == "arm64" and not firmware():
        out.append(("an arm64 box starts from QEMU's UEFI firmware, which Homebrew's QEMU includes", "brew reinstall qemu"))
    return out


def accel():
    """kvm (Linux), hvf (Mac), or tcg (plain emulation: works anywhere, slowly). Plus a hint when kvm is close."""
    if sys.platform == "darwin":
        return "hvf", ""
    if os.access("/dev/kvm", os.R_OK | os.W_OK):
        return "kvm", ""
    if os.path.exists("/dev/kvm"):
        return "tcg", ("your computer can run the box at full speed: run `sudo usermod -aG kvm %s`, log out and in, "
                       "and the next start uses it" % os.environ.get("USER", "$USER"))
    return "tcg", ""


def firmware():
    for p in ("/opt/homebrew/share/qemu/edk2-aarch64-code.fd", "/usr/local/share/qemu/edk2-aarch64-code.fd",
              "/usr/share/qemu-efi-aarch64/QEMU_EFI.fd", "/usr/share/AAVMF/AAVMF_CODE.fd"):
        if os.path.exists(p):
            return p
    return ""


# ---------------------------------------------------------------- the box's own files
def state():
    p = os.path.join(BOX, "box.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def save(s):
    os.makedirs(BOX, mode=0o700, exist_ok=True)
    with open(os.path.join(BOX, "box.json"), "w", encoding="utf-8") as f:
        json.dump(s, f, indent=1)
    if os.name != "nt":
        os.chmod(os.path.join(BOX, "box.json"), 0o600)


def repo_tar():
    """This copy of DERPYBase, to install inside the box: the files git tracks if it's a clone, else the folder."""
    files = []
    try:
        out = subprocess.run(["git", "-C", ROOT, "ls-files", "-z"], capture_output=True, check=True).stdout
        files = [f for f in out.decode().split("\0") if f]
    except (OSError, subprocess.CalledProcessError):
        for d, dirs, names in os.walk(ROOT):
            dirs[:] = [x for x in dirs if x not in SKIP]
            files += [os.path.relpath(os.path.join(d, n), ROOT) for n in names]
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as t:
        for f in sorted(files):
            p = os.path.join(ROOT, f)
            if os.path.isfile(p) and not os.path.islink(p):
                t.add(p, arcname="derpybase/" + f, recursive=False)
    return buf.getvalue()


USER_DATA = r"""#cloud-config
ssh_pwauth: false
disable_root: true
users:
  - default
  - name: derpy
    shell: /bin/bash
    lock_passwd: true
write_files:
  - path: /usr/local/bin/derpy-forward
    permissions: "0755"
    content: |
      #!/usr/bin/env python3
      # The box's door: QEMU forwards your computer's 127.0.0.1:{port} to port 18765 here, and this hands each
      # connection to Derpy Home, which listens only on the box's own 127.0.0.1 (its own guards stay as they are).
      import socket, threading
      def pump(a, b):
          try:
              while True:
                  d = a.recv(65536)
                  if not d:
                      break
                  b.sendall(d)
          except OSError:
              pass
          for s in (a, b):
              try:
                  s.shutdown(socket.SHUT_RDWR)
              except OSError:
                  pass
      srv = socket.socket(); srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
      srv.bind(("0.0.0.0", 18765)); srv.listen(32)
      while True:
          c, _ = srv.accept()
          try:
              h = socket.create_connection(("127.0.0.1", {port}))
          except OSError:
              c.close(); continue
          threading.Thread(target=pump, args=(c, h), daemon=True).start()
          threading.Thread(target=pump, args=(h, c), daemon=True).start()
  - path: /usr/local/bin/derpy-start
    permissions: "0755"
    content: |
      #!/bin/sh
      # Derpy Home from the installer if it finished, else from the VM's own Python (Home is standard library only).
      export DERPY_PORT={port} DERPY_NO_BROWSER=1
      if [ -x "$HOME/.local/bin/derpy" ]; then exec "$HOME/.local/bin/derpy" home --no-open; fi
      exec python3 /opt/derpybase-src/derpybase/installer/derpy.py home --no-open
  - path: /usr/local/bin/derpy-say-token
    permissions: "0755"
    content: |
      #!/bin/sh
      # Tell the computer outside (on the serial console only) the token Home asks for.
      for i in $(seq 1 600); do
        t=$(python3 -c "import json,os;print(json.load(open(os.path.expanduser('~derpy/.derpybase/config.json'))).get('home_token',''))" 2>/dev/null)
        if [ -n "$t" ] && python3 -c "import socket;socket.create_connection(('127.0.0.1',{port}),2)" 2>/dev/null; then
          echo "DERPY-BOX-TOKEN $t" > /dev/ttyS0 2>/dev/null; echo "DERPY-BOX-TOKEN $t" > /dev/ttyAMA0 2>/dev/null; exit 0
        fi
        sleep 2
      done
  - path: /usr/local/bin/derpy-residents
    permissions: "0755"
    content: |
      #!/bin/sh
      # The residents: a local model in the box, so Derpy works local-first. Runs after Home is up; never blocks it.
      M="{model}"
      [ -n "$M" ] || exit 0
      exec >> /var/log/derpy-residents.log 2>&1
      export HOME=/root   # a systemd unit has no HOME, and the ollama client won't run without one
      trap 'echo "DERPY-BOX-STEP the residents could not be set up (see /var/log/derpy-residents.log in the box): $(tail -n 2 /var/log/derpy-residents.log | tr "\n" " ")" > /dev/ttyS0 2>/dev/null' EXIT
      set -e
      echo "DERPY-BOX-STEP fetching the residents' runtime (Ollama) and $M" > /dev/ttyS0 2>/dev/null || true
      if ! command -v zstd >/dev/null || ! command -v curl >/dev/null; then
        apt-get update -q && apt-get install -y -q zstd curl
      fi
      if ! [ -x /usr/bin/ollama ]; then
        A=$(uname -m); case "$A" in aarch64|arm64) A=arm64;; *) A=amd64;; esac
        # pinned and hashed rows (modules/fleet/ollama.csv), never an unpinned download piped into tar as root
        case "$A" in amd64) U="{ollama_amd64_url}"; S="{ollama_amd64_sha}";; *) U="{ollama_arm64_url}"; S="{ollama_arm64_sha}";; esac
        if [ -z "$U" ] || [ -z "$S" ]; then
          echo "Ollama for $A isn't pinned in modules/fleet/ollama.csv yet (on a computer with the internet: python modules/fleet/box.py pin-ollama VERSION)"
          exit 1
        fi
        (
          archive=$(mktemp /tmp/derpy-ollama.XXXXXXXX)
          trap 'rm -f -- "$archive"' EXIT
          curl -fsSL "$U" -o "$archive"
          echo "$S  $archive" | sha256sum -c -
          tar x --zstd -C /usr -f "$archive"
        )
        id ollama >/dev/null 2>&1 || useradd -r -s /bin/false -U -m -d /usr/share/ollama ollama
      fi
      systemctl daemon-reload; systemctl enable --now derpy-ollama.service
      for i in $(seq 1 60); do curl -fsS http://127.0.0.1:11434/api/version >/dev/null 2>&1 && break; sleep 2; done
      OLLAMA_HOST=127.0.0.1:11434 ollama pull "$M"
      # Ready means the customized model with its standing prompt, never the bare base (audit3 CX-05): a missing
      # preamble, a failed create, or a model that doesn't carry the prompt stops here with no residents.json, so
      # derpy-residents.service (ConditionPathExists=!residents.json) tries again on the next boot.
      [ -s /etc/derpy/DERPY.md ] || {{ echo "no standing prompt at /etc/derpy/DERPY.md"; exit 1; }}
      Q=$(printf '%s%s%s' '"' '"' '"')   # the Modelfile's triple quote, spelled so it can't close this string
      # num_ctx: DERPY.md is about 8.7 KB (2,000+ tokens), past Ollama's default context, which would cut it from the front
      {{ printf 'FROM %s\nPARAMETER num_ctx 8192\nSYSTEM %s\n' "$M" "$Q"; sed 's/"\{{3,\}}/"/g' /etc/derpy/DERPY.md; printf '\n%s\n' "$Q"; }} > /etc/derpy/Modelfile
      OLLAMA_HOST=127.0.0.1:11434 ollama create derpy -f /etc/derpy/Modelfile
      OLLAMA_HOST=127.0.0.1:11434 ollama show derpy --modelfile > /etc/derpy/Modelfile.active
      if ! python3 - /etc/derpy/Modelfile /etc/derpy/Modelfile.active <<'READBACK'
      import sys

      def pair(text):
          fields = text.split(None, 1)
          if len(fields) != 2:
              sys.exit(1)
          return fields

      def inspect(path):
          systems, contexts = [], []
          with open(path, encoding="utf-8") as lines:
              for line in lines:
                  line = line.strip()
                  if not line or line.startswith("#"):
                      continue
                  command, value = pair(line)
                  command = command.upper()
                  if command in ("PARAMETER", "MESSAGE"):
                      key, value = pair(value)
                  # Consume the whole quoted value, even for directives we ignore.
                  # Ollama can print a bare line, one double quote or three per side.
                  if value.startswith('"'):
                      delim = chr(34) * (3 if value.startswith(chr(34) * 3) else 1)
                      parts = []
                      rest = value[len(delim):]
                      while True:
                          chunk, close, tail = rest.partition(delim)
                          # Extra quotes contiguous with a triple close belong to the value.
                          if close and len(delim) == 3:
                              chunk += tail[:len(tail) - len(tail.lstrip(chr(34)))]
                              tail = tail.lstrip(chr(34))
                          parts.append(chunk)
                          if close:
                              if tail.strip():
                                  sys.exit(1)
                              break
                          rest = next(lines, None)
                          if rest is None:
                              sys.exit(1)
                      value = " ".join(parts)
                  if command == "SYSTEM":
                      systems.append(value.split())
                  elif command == "PARAMETER" and key.lower() == "num_ctx":
                      contexts.append(value.strip())
          return systems, contexts

      expected, _ = inspect(sys.argv[1])
      actual, contexts = inspect(sys.argv[2])
      if len(expected) != 1 or not expected[0] or actual != expected:
          sys.exit(1)
      if not contexts or any(value != "8192" for value in contexts):
          sys.exit(1)
      READBACK
      then
        echo "the derpy model doesn't carry its standing prompt"
        exit 1
      fi
      mkdir -p ~derpy/.derpybase
      printf '{{"runtime": "ollama", "url": "http://127.0.0.1:11434", "model": "derpy", "base": "%s", "family": "open-models", "tier": "local-first", "preamble": "/etc/derpy/DERPY.md"}}\n' "$M" > ~derpy/.derpybase/residents.json.tmp
      chown derpy: ~derpy/.derpybase/residents.json.tmp
      mv ~derpy/.derpybase/residents.json.tmp ~derpy/.derpybase/residents.json
      trap - EXIT
      echo "DERPY-BOX-STEP residents ready: $M" > /dev/ttyS0 2>/dev/null || true
  - path: /etc/systemd/system/derpy-ollama.service
    content: |
      [Unit]
      Description=The residents' model runtime (Ollama), on the box's own loopback only
      After=network-online.target
      [Service]
      User=ollama
      Group=ollama
      Environment=OLLAMA_HOST=127.0.0.1:11434
      ExecStart=/usr/bin/ollama serve
      Restart=always
      [Install]
      WantedBy=multi-user.target
  - path: /etc/systemd/system/derpy-residents.service
    content: |
      [Unit]
      Description=Set up the residents (a local model) in the box; tried again each start until it's done
      After=derpy-home.service network-online.target
      ConditionPathExists=!/home/derpy/.derpybase/residents.json
      [Service]
      Type=oneshot
      ExecStart=/usr/local/bin/derpy-residents
      TimeoutStartSec=3600
      [Install]
      WantedBy=multi-user.target
  - path: /etc/systemd/system/derpy-home.service
    content: |
      [Unit]
      Description=Derpy Home
      After=network-online.target
      [Service]
      User=derpy
      WorkingDirectory=/home/derpy
      ExecStart=/usr/local/bin/derpy-start
      Restart=always
      [Install]
      WantedBy=multi-user.target
  - path: /etc/systemd/system/derpy-forward.service
    content: |
      [Unit]
      Description=The box's door to Derpy Home
      [Service]
      ExecStart=/usr/local/bin/derpy-forward
      Restart=always
      DynamicUser=yes
      [Install]
      WantedBy=multi-user.target
  - path: /etc/systemd/system/derpy-say-token.service
    content: |
      [Unit]
      Description=Tell the computer outside Derpy Home's token
      After=derpy-home.service
      [Service]
      Type=oneshot
      ExecStart=/usr/local/bin/derpy-say-token
      [Install]
      WantedBy=multi-user.target
runcmd:
  - [systemctl, disable, --now, ssh.socket, ssh.service]
  - [sh, -c, "echo DERPY-BOX-STEP fetching DERPYBase > /dev/ttyS0; mkdir -p /opt/derpybase-src && python3 -c \"import urllib.request as u;r=u.Request('http://{guest}/box.tar.gz',headers={{'X-Token':'{token}'}});open('/opt/derpybase-src/src.tgz','wb').write(u.urlopen(r).read())\" && tar -xzf /opt/derpybase-src/src.tgz -C /opt/derpybase-src && chmod -R a+rX /opt/derpybase-src"]
  - [sh, -c, "echo DERPY-BOX-STEP running the installer > /dev/ttyS0; timeout 1200 su - derpy -c 'sh /opt/derpybase-src/derpybase/installer/install.sh --source /opt/derpybase-src/derpybase --yes --no-open' > /var/log/derpy-install.log 2>&1 && echo DERPY-BOX-STEP installed > /dev/ttyS0 || echo DERPY-BOX-STEP the installer could not finish, so Home runs on the box's own Python > /dev/ttyS0"]
  - [sh, -c, "F=/opt/derpybase-src/derpybase/modules/handover/DERPY.md; if [ -f $F ]; then mkdir -p /etc/derpy ~derpy/DERPYBase && cp $F /etc/derpy/DERPY.md && cp $F ~derpy/DERPYBase/AGENTS.md && chown derpy: ~derpy/DERPYBase ~derpy/DERPYBase/AGENTS.md; fi"]
  - [systemctl, daemon-reload]
  - [systemctl, enable, --now, derpy-forward.service, derpy-home.service, derpy-say-token.service]
  - [systemctl, enable, derpy-residents.service]
  - [systemctl, start, --no-block, derpy-residents.service]
"""
RESIDENTS_MODEL = "llama3.2:3b"   # Meta's 3B instruct model, about 2 GB: runs on a CPU in the box's 8 GB
RESIDENTS_MIN_HOST_MB = 15000      # a "16 GB" computer: the kernel keeps some, so it reports about 15.6 GB


def host_mem_mb():
    """This computer's memory, in MB (0 if it can't tell)."""
    try:
        if sys.platform == "darwin":
            return int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout) // 2**20
        if sys.platform == "win32":
            import ctypes
            class MemoryStatus(ctypes.Structure):
                _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32),
                            ("total", ctypes.c_uint64), ("remaining", ctypes.c_uint64 * 6)]
            status = MemoryStatus()
            status.length = ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return status.total // 2**20
            return 0
        with open("/proc/meminfo") as f:
            return int(f.readline().split()[1]) // 1024
    except (OSError, ValueError):
        return 0


OLLAMA_CSV = os.path.join(HERE, "ollama.csv")
OLLAMA_URL = "https://github.com/ollama/ollama/releases/download/v%s/ollama-linux-%s.tar.zst"
OLLAMA_URL_OK = re.compile(r"https://github\.com/ollama/ollama/releases/download/v[0-9][0-9A-Za-z.-]*/"
                           r"ollama-linux-(amd64|arm64)\.tar\.zst")


def ollama_rows(path=None):
    """{arch: row} from ollama.csv: the residents' runtime, pinned to a release and its SHA-256 (CW-P2-3, audit3).
    A blank row means not pinned yet; anything else that isn't a GitHub release URL and a hash is refused."""
    with open(path or OLLAMA_CSV, newline="", encoding="utf-8") as f:
        rows = {r["arch"]: r for r in csv.DictReader(f)}
    for arch, r in rows.items():
        if (r["url"] or r["sha256"]) and not (OLLAMA_URL_OK.fullmatch(r["url"]) and r["url"].endswith(arch + ".tar.zst")
                                              and re.fullmatch(r"[0-9a-f]{64}", r["sha256"])):
            raise ValueError("ollama.csv %s: a GitHub release URL and its SHA-256, or both blank" % arch)
    return rows


def ollama_pins():
    rows = ollama_rows()
    return {"ollama_%s_%s" % (a, k): rows.get(a, {}).get(c, "") for a in ("amd64", "arm64")
            for k, c in (("url", "url"), ("sha", "sha256"))}


def _download_chunks(url):
    with urllib.request.urlopen(url, timeout=600) as r:
        for chunk in iter(lambda: r.read(1 << 20), b""):
            yield chunk


def pin_ollama(version, path=None, fetch=None):
    """box.py pin-ollama VERSION: download both Linux builds of that Ollama release, hash them, and write the rows
    the box checks before it installs anything. Run it on a computer with the internet; commit the rows."""
    if not re.fullmatch(r"[0-9]+(\.[0-9]+){1,3}(-rc[0-9]+)?", version or ""):
        raise ValueError("pin-ollama VERSION, like 0.13.5")
    fetch = fetch or _download_chunks
    out = []
    for arch in ("amd64", "arm64"):
        url = OLLAMA_URL % (version, arch)
        h = hashlib.sha256()
        got = fetch(url)
        for chunk in ([got] if isinstance(got, (bytes, bytearray)) else got):
            h.update(chunk)
        out.append({"arch": arch, "url": url, "sha256": h.hexdigest(),
                    "pinned_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "why": "the residents' runtime in the box; checked with sha256sum before tar runs as root"})
    with open(path or OLLAMA_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["arch", "url", "sha256", "pinned_at", "why"], lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    return out


class Seed:
    """What the box reads on its first boot, from 127.0.0.1 through QEMU's guest forward: its cloud-init seed and
    this copy of DERPYBase. Asked for with the box's own token; nothing else is served."""

    def __init__(self, token, port, model=""):
        if model and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}", model):
            raise ValueError("invalid model name")
        self.token, self.port, self.model, self.tar = token, port, model, None

    def seed(self, tok):
        if not self.member_for(tok):
            return None
        return {"meta-data": "instance-id: derpy-box\nlocal-hostname: derpy-box\n",
                "user-data": USER_DATA.format(guest=GUEST, token=self.token, port=self.port, model=self.model,
                                              **ollama_pins()),
                "vendor-data": "", "network-config": ""}

    def member_for(self, tok):
        return "box" if tok and tok.isascii() and fleet.secrets.compare_digest(tok, self.token) else None


class SeedHandler(fleet.RelayHandler):
    def do_GET(self):
        h, parts = self.server.fleet, self.path.strip("/").split("/")
        if parts[0] == "seed" and len(parts) == 3:
            s = h.seed(parts[1])
            return self._send(200, s[parts[2]].encode(), "text/plain") if s and parts[2] in s else self._send(404)
        if parts == ["box.tar.gz"] and len(self.headers.get_all("X-Token", [])) == 1 and h.member_for(self.headers.get("X-Token", "")):
            if h.tar is None:
                h.tar = repo_tar()
            return self._send(200, h.tar)
        self._send(404)

    def do_PUT(self):
        self._send(403)


def serve_seed(seed):
    import http.server
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), SeedHandler)
    srv.daemon_threads = True
    srv.fleet = seed
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def free_port(want):
    for p in [want] + list(range(want + 1, want + 50)):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", p))
                return p
            except OSError:
                continue
    raise RuntimeError("no free port near %d" % want)


# ---------------------------------------------------------------- the box itself
def pid():
    try:
        p = int(open(os.path.join(BOX, "qemu.pid")).read().strip())
        os.kill(p, 0)
        return p
    except (OSError, ValueError):
        return None


def url(s):
    return "http://127.0.0.1:%d/?t=%s" % (s["port"], s["token"]) if s.get("token") else ""


def qemu_cmd(s, relay_port):
    """The box's QEMU line. Unlike a fleet VM (restrict=on: the relay and nothing else), the box needs the internet
    (apt, the pinned Ollama, models) and Home's one port forward to 127.0.0.1, so its user net isn't restricted;
    the guest reaches what any program of yours could (AG-P1-13b, audit3, explained)."""
    acc, _hint = accel()
    a = arch()
    disk = os.path.join(BOX, "disk.qcow2")
    net = "user,id=n0,hostfwd=tcp:127.0.0.1:%d-:18765" % s["port"]   # the door: see derpy-forward
    if relay_port:
        net += ",guestfwd=tcp:%s-cmd:%s" % (GUEST, fleet.bridge_command(relay_port))
    cmd = [qemu_binary(), "-accel", acc, "-smp", str(s["cpus"]), "-m", str(s["mem_mb"]), "-display", "none",
           "-drive", "file=%s,if=virtio" % disk.replace(",", ",,"), "-netdev", net, "-device", "virtio-net-pci,netdev=n0",
           "-serial", "file:" + os.path.join(BOX, "serial.log"), "-pidfile", os.path.join(BOX, "qemu.pid"),
           "-monitor", "unix:%s,server,nowait" % os.path.join(BOX, "monitor.sock").replace(",", ",,"), "-daemonize"]
    if a == "arm64":
        cmd += ["-M", "virt", "-cpu", "host" if acc != "tcg" else "max", "-bios", firmware()]
    else:
        cmd += ["-cpu", "host" if acc == "kvm" else "max"]
    if relay_port:
        cmd += ["-smbios", "type=1,serial=ds=nocloud;s=http://%s/seed/%s/" % (GUEST, s["seed_token"])]
    return cmd


def wait_for_token(s, limit):
    log = os.path.join(BOX, "serial.log")
    t0, said = time.time(), set()
    while time.time() - t0 < limit:
        if not pid():
            raise RuntimeError("the box stopped while starting; its console is in " + log)
        text = open(log, "rb").read().decode("utf-8", "replace") if os.path.exists(log) else ""
        for line in text.splitlines():
            if "DERPY-BOX-STEP" in line and line not in said:
                said.add(line)
                say(line.split("DERPY-BOX-STEP", 1)[1].strip())
            if "DERPY-BOX-TOKEN " in line:
                value = line.split("DERPY-BOX-TOKEN ", 1)[1].strip()
                if re.fullmatch(r"[A-Za-z0-9_-]{16,256}", value):
                    return value
        time.sleep(2)
    raise RuntimeError("Derpy Home didn't answer within %d minutes; the box's console is in %s" % (limit // 60, log))


def up(cpus=2, mem_mb=None, disk_gb=20, port=8765, open_browser=True, limit=40 * 60, residents=None):
    """residents: True, False, or None (on when this computer has the memory for a local model)."""
    todo = needs()
    if todo:
        say("one thing first, and it needs you:")
        for why, line in todo:
            print("\n    %s\n    (%s)\n" % (line, why))
        say("then run this again.")
        return 3
    acc, hint = accel()
    if hint:
        say(hint)
    s = state()
    if pid():
        say("the box is already running: " + (url(s) or "Derpy Home hasn't said its address yet"))
        return 0
    first = not os.path.exists(os.path.join(BOX, "disk.qcow2"))
    relay = None
    if first:
        os.makedirs(BOX, mode=0o700, exist_ok=True)   # the console log carries Home's token: yours only
        key = "ubuntu-24.04" if arch() == "amd64" else "ubuntu-24.04-arm64"
        base, img = fleet.QemuProvider(BOX).fetch_image(key)
        say("starting from %s (checked against its pinned SHA-256)" % img["os"])
        subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", "-b", os.path.abspath(base), "-F", "qcow2",
                        os.path.join(BOX, "disk.qcow2"), "%dG" % disk_gb], check=True)
        have = host_mem_mb()
        if residents is None:
            residents = have >= RESIDENTS_MIN_HOST_MB
            if not residents:
                say("no local model this time: this computer has %s of memory, and the residents want %d GB "
                    "(add --residents to have them anyway)" % ("%d GB" % (have // 1024) if have else "an unknown amount",
                                                               16))
        mem_mb = mem_mb or (8192 if residents else 4096)
        s = {"cpus": cpus, "mem_mb": mem_mb, "port": free_port(port), "seed_token": fleet.secrets.token_urlsafe(24),
             "made": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "accel": acc,
             "residents": RESIDENTS_MODEL if residents else ""}
        save(s)
        if residents:
            say("the residents come along: %s, a local model, so Derpy works local-first (it downloads after Home "
                "is up)" % RESIDENTS_MODEL)
        relay = serve_seed(Seed(s["seed_token"], s["port"], s["residents"]))
    if os.path.exists(os.path.join(BOX, "serial.log")):
        os.replace(os.path.join(BOX, "serial.log"), os.path.join(BOX, "serial.previous.log"))
    say("starting the box (%s, %d CPUs, %d MB)%s" % (acc, s["cpus"], s["mem_mb"],
                                                   "; the first start installs DERPYBase inside" if first else ""))
    subprocess.run(qemu_cmd(s, relay.server_address[1] if relay else 0), check=True, capture_output=True)
    try:
        s["token"] = wait_for_token(s, limit)
    finally:
        if relay:
            relay.shutdown()
    save(s)
    u = url(s)
    say("Derpy Home is open at " + u)
    say("only your computer can reach it. `box.py stop` shuts the box down; everything in it stays.")
    if open_browser and not os.environ.get("DERPY_NO_BROWSER"):
        webbrowser.open(u)
    return 0


def stop(wait=150):
    p = pid()
    if not p:
        say("the box isn't running")
        return 0
    try:
        with socket.socket(socket.AF_UNIX) as m:
            m.connect(os.path.join(BOX, "monitor.sock"))
            m.sendall(b"system_powerdown\n")
    except OSError:
        pass
    for _ in range(wait * 2):
        if not pid():
            say("the box is shut down; everything in it stays")
            return 0
        time.sleep(0.5)
    os.kill(p, 15)
    for _ in range(40):   # wait until it's really gone: QEMU removes its pid file as it exits, and a box started
        if not pid():     # again too soon would lose its own
            break
        time.sleep(0.25)
    say("the box didn't shut down by itself in %d s, so it was stopped" % wait)
    return 0


def down(yes=False):
    if not yes:
        say("this deletes the box and everything in it (your files inside it too). Add --yes to go ahead.")
        return 2
    if pid():
        stop()
    for name in ("disk.qcow2", "box.json", "serial.log", "serial.previous.log", "qemu.pid", "monitor.sock"):
        try:
            os.remove(os.path.join(BOX, name))
        except OSError:
            pass
    say("the box is deleted (the downloaded image stays in %s, for next time)" % os.path.join(BOX, "images"))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Derpy in a box: your DERPYBase inside a Linux VM of its own.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    u = sub.add_parser("up", help="make the box (first time) or start it, then open Derpy Home")
    u.add_argument("--cpus", type=int, default=2)
    u.add_argument("--mem-mb", type=int, default=None, help="default 8192 with the residents, else 4096")
    r = u.add_mutually_exclusive_group()
    r.add_argument("--residents", dest="residents", action="store_true", default=None,
                   help="put a local model in the box (on by itself with 16 GB of memory or more)")
    r.add_argument("--no-residents", dest="residents", action="store_false")
    u.add_argument("--disk-gb", type=int, default=20)
    u.add_argument("--port", type=int, default=8765)
    u.add_argument("--no-open", action="store_true")
    sub.add_parser("url", help="print Derpy Home's address")
    sub.add_parser("status")
    sub.add_parser("stop", help="shut the box down; everything in it stays")
    d = sub.add_parser("down", help="delete the box and everything in it")
    d.add_argument("--yes", action="store_true")
    po = sub.add_parser("pin-ollama", help="pin the residents' runtime: download, hash, write ollama.csv")
    po.add_argument("version")
    a = ap.parse_args(argv)
    if a.cmd == "pin-ollama":
        for r in pin_ollama(a.version):
            print("%s %s %s" % (r["arch"], r["sha256"], r["url"]))
        return 0
    if a.cmd == "up":
        return up(a.cpus, a.mem_mb, a.disk_gb, a.port, not a.no_open, residents=a.residents)
    if a.cmd == "url":
        print(url(state()) or "the box hasn't started Derpy Home yet")
        return 0
    if a.cmd == "status":
        s = state()
        print(json.dumps({"running": bool(pid()), "url": url(s), "made": s.get("made"), "accel": accel()[0],
                          "residents": s.get("residents", ""),
                          "needs": [line for _w, line in needs()]}, indent=1))
        return 0
    if a.cmd == "stop":
        return stop()
    return down(a.yes)


if __name__ == "__main__":
    sys.exit(main())
