# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The LAN view: let one front PC on the home network use this computer's Derpy Home. Off until `derpy share on`.

Everything it may do is rows in share-rows.csv: its port, the firewall rule's name and profile, the paths a front PC
never reaches, and the plain "what this opens" note. Standard library only."""
import csv
import ipaddress
import posixpath
import re
import secrets
import socket
import subprocess
import sys
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]+$")
BOX_RE = re.compile(r"^[a-z0-9-]+$")


def rows(kind=None):
    with open(HERE / "share-rows.csv", newline="", encoding="utf-8") as fh:
        out = list(csv.DictReader(fh))
    return [r for r in out if kind is None or r["kind"] == kind]


def setting(key):
    return next(r["value"] for r in rows("setting") if r["key"] == key)


def denied():
    return {r["key"] for r in rows("deny")}


def normalize_path(path):
    """Canonical lowercase POSIX path for deny-list checks: decodes up to two percent-encoding passes, turns
    backslashes into slashes, collapses repeated slashes, and resolves dot segments."""
    p = str(path or "")
    for _ in range(2):
        u = urllib.parse.unquote(p)
        if u == p:
            break
        p = u
    p = p.replace("\\", "/")
    p = re.sub(r"/+", "/", p)
    if not p.startswith("/"):
        p = "/" + p
    p = posixpath.normpath(p)
    if not p.startswith("/"):
        p = "/" + p
    if len(p) > 1 and p.endswith("/"):
        p = p.rstrip("/")
    return p.lower()


def is_denied(path):
    norm = normalize_path(path)
    return any(norm == d or norm.startswith(d + "/") for d in (normalize_path(x) for x in denied()))


def opens():
    return [r["value"] for r in sorted(rows("opens"), key=lambda r: int(r["key"]))]


HOME_NETS = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "fc00::/7")]


def canonical_ip(addr):
    """Canonical IPv4 or IPv6 text, or '' for invalid addresses, IPv6 zone IDs, and IPv4-mapped IPv6."""
    if not isinstance(addr, str):
        return ""
    s = addr.strip()
    if not s or "%" in s or any(ord(ch) < 32 for ch in s):
        return ""
    try:
        ip = ipaddress.ip_address(s)
    except ValueError:
        return ""
    if ip.version == 6 and ip.ipv4_mapped is not None:
        return ""
    return ip.compressed


def is_ip(addr):
    """True if addr parses as an IP literal (even one outside home_net, such as 8.8.8.8 or 127.0.0.1)."""
    return bool(canonical_ip(addr))


def home_net(addr, nets=None):
    """True for an address on a home or office network: 10.x, 172.16-31.x, 192.168.x or IPv6 ULA. Never loopback,
    never a public address, never link-local (169.254.x, which Windows hands out when the network is broken)."""
    c = canonical_ip(addr)
    if not c:
        return False
    ip = ipaddress.ip_address(c)
    return any(ip in n for n in (nets or HOME_NETS) if n.version == ip.version)


def valid_port(port):
    if isinstance(port, bool):
        raise ValueError("port must be an integer between 1 and 65535")
    if isinstance(port, str):
        s = port.strip()
        if not s.isdigit():
            raise ValueError("port must be an integer between 1 and 65535")
        p = int(s)
    elif isinstance(port, int):
        p = port
    else:
        raise ValueError("port must be an integer between 1 and 65535")
    if not (1 <= p <= 65535):
        raise ValueError("port must be between 1 and 65535")
    return p


def host_header(bind, port):
    c = canonical_ip(bind) or str(bind)
    p = valid_port(port)
    return "[%s]:%d" % (c, p) if ":" in c else "%s:%d" % (c, p)


def lan_address(toward="192.168.0.1"):
    """This computer's address on the network that reaches `toward`. A UDP connect sends nothing."""
    c = canonical_ip(str(toward or ""))
    fam = socket.AF_INET6 if (c and ":" in c) else socket.AF_INET
    target = c or ("192.168.0.1" if fam == socket.AF_INET else "fd00::1")
    s = socket.socket(fam, socket.SOCK_DGRAM)
    try:
        s.connect((target, 9))
        return canonical_ip(s.getsockname()[0])
    except OSError:
        return ""
    finally:
        s.close()


def validate_share(sh, home_token="", allow_loopback=False):
    """Validate a saved or planned share config dict; returns a canonical copy or raises ValueError."""
    if not isinstance(sh, dict):
        raise ValueError("share config must be an object")
    c_for = canonical_ip(sh.get("for", ""))
    c_bind = canonical_ip(sh.get("bind", ""))
    if not c_for or not c_bind:
        raise ValueError("share addresses must be valid IP addresses")
    ip_for = ipaddress.ip_address(c_for)
    ip_bind = ipaddress.ip_address(c_bind)
    if ip_for.version != ip_bind.version:
        raise ValueError("front PC and bind address must use the same IP family")
    if allow_loopback and ip_for.is_loopback and ip_bind.is_loopback:
        pass
    elif not (home_net(c_for) and home_net(c_bind)):
        raise ValueError("LAN view addresses must be on a home network")
    port = valid_port(sh.get("port"))
    tok = sh.get("token")
    min_len = int(setting("min_token_len"))
    if not isinstance(tok, str) or len(tok) < min_len or not TOKEN_RE.fullmatch(tok):
        raise ValueError("LAN view pairing code must be at least %d safe characters" % min_len)
    if home_token and secrets.compare_digest(tok, str(home_token)):
        raise ValueError("LAN view pairing code must differ from Home's own code")
    return {"for": c_for, "bind": c_bind, "port": port, "token": tok}


def plan(front_ip, bind=None, port=None):
    """The share to switch on: {for, bind, port, token}. Refuses anything that isn't one home-network address."""
    if not home_net(front_ip):
        raise SystemExit("%s isn't an address on a home network (10.x, 172.16-31.x, 192.168.x or IPv6 ULA): the "
                         "LAN view only ever opens to one computer on your own network." % front_ip)
    c_for = canonical_ip(front_ip)
    bind = bind if bind is not None else lan_address(c_for)
    if not home_net(bind):
        raise SystemExit("This computer's address toward %s is %r, which isn't a home-network address, so the LAN "
                         "view stays off." % (c_for, bind))
    c_bind = canonical_ip(bind)
    if ipaddress.ip_address(c_for).version != ipaddress.ip_address(c_bind).version:
        raise SystemExit("Front PC (%s) and this computer (%s) use different IP families, so the LAN view stays off."
                         % (c_for, c_bind))
    try:
        p = valid_port(setting("port") if port is None else port)
    except ValueError as e:
        raise SystemExit("Invalid LAN view port: %s" % e)
    return {"for": c_for, "bind": c_bind, "port": p, "token": secrets.token_urlsafe(24)}


def url(share):
    return "http://%s/?t=%s" % (host_header(share["bind"], share["port"]), share["token"])


def offer_body(share, box):
    """What goes on the link for the front PC: where to look, for whom. 'off' retires it."""
    return "off" if not share else "url=%s for=%s box=%s" % (url(share), share["for"], box)


def validate_offer(offer, expected_box=None):
    """Strictly validate a LAN view offer read from the shared link. Returns a normalized offer or raises ValueError."""
    if not isinstance(offer, dict):
        raise ValueError("offer must be a mapping")
    raw_url, raw_for, raw_box = offer.get("url"), offer.get("for"), offer.get("box")
    if not all(isinstance(v, str) and v for v in (raw_url, raw_for, raw_box)):
        raise ValueError("offer is missing url, for, or box")
    if any(ch.isspace() or ord(ch) < 32 for v in (raw_url, raw_for, raw_box) for ch in v):
        raise ValueError("offer contains whitespace or control characters")
    if not BOX_RE.fullmatch(raw_box):
        raise ValueError("bad box name in offer")
    if expected_box is not None and raw_box != expected_box:
        raise ValueError("offer box %r does not match %r" % (raw_box, expected_box))
    u = urllib.parse.urlsplit(raw_url)
    if u.scheme != "http" or u.username is not None or u.password is not None:
        raise ValueError("offer url must be plain http with no credentials")
    if u.path not in ("", "/") or u.fragment:
        raise ValueError("offer url must target the root path only")
    bind = canonical_ip(u.hostname or "")
    if not home_net(bind):
        raise ValueError("offer url host is not a home-network address")
    try:
        port = valid_port(u.port)
    except ValueError as e:
        raise ValueError("offer url has an invalid port: %s" % e)
    c_for = canonical_ip(raw_for)
    if not home_net(c_for):
        raise ValueError("offer target is not a home-network address")
    if ipaddress.ip_address(bind).version != ipaddress.ip_address(c_for).version:
        raise ValueError("offer host and target use different IP families")
    q = urllib.parse.parse_qs(u.query, keep_blank_values=True)
    if set(q.keys()) != {"t"} or len(q["t"]) != 1:
        raise ValueError("offer url must carry only the pairing code")
    tok = q["t"][0]
    min_len = int(setting("min_token_len"))
    if len(tok) < min_len or not TOKEN_RE.fullmatch(tok):
        raise ValueError("offer pairing code is invalid")
    return {"url": "http://%s/?t=%s" % (host_header(bind, port), tok), "for": c_for, "box": raw_box,
            "bind": bind, "port": port, "token": tok}


def parse_offer(body, expected_box=None):
    if not body or body.strip() == "off":
        return None
    raw = dict(p.split("=", 1) for p in body.split() if "=" in p)
    try:
        return validate_offer(raw, expected_box=expected_box)
    except ValueError:
        return None


def firewall_commands(share, on=True):
    """The Windows Defender Firewall commands (netsh, built in): one named rule, inbound TCP, this port, the front
    PC's address only, Private profile only. On always deletes any earlier rule of that name first so previous front
    PC addresses never stack; off deletes the rule by its name."""
    name = setting("firewall_rule")
    delete_cmd = ["netsh", "advfirewall", "firewall", "delete", "rule", "name=%s" % name]
    if not on:
        return [delete_cmd]
    c_bind = canonical_ip((share or {}).get("bind", ""))
    c_for = canonical_ip((share or {}).get("for", ""))
    if not (home_net(c_bind) and home_net(c_for)):
        raise ValueError("firewall rule addresses must be on a home network")
    if ipaddress.ip_address(c_bind).version != ipaddress.ip_address(c_for).version:
        raise ValueError("firewall rule addresses must use the same IP family")
    port = valid_port((share or {}).get("port"))
    return [delete_cmd,
            ["netsh", "advfirewall", "firewall", "add", "rule", "name=%s" % name, "dir=in", "action=allow",
             "protocol=TCP", "localip=%s" % c_bind, "localport=%d" % port,
             "remoteip=%s" % c_for, "profile=%s" % setting("firewall_profile")]]


def apply_firewall(share, on=True, run=subprocess.run):
    """Returns (done, the commands). Not done = no administrator here: the person runs them in an admin window."""
    cmds = firewall_commands(share, on)
    if sys.platform != "win32":
        return True, []          # Mac/Linux: no firewall rule is ours to add; the address check still holds
    done = True
    for c in cmds:
        r = run(c, capture_output=True, text=True)
        is_del = "delete" in c
        if r.returncode != 0 and not (is_del and "No rules match" in (r.stdout or "")):
            done = False
    return done, cmds


def quote(cmd):
    return " ".join('"%s"' % a if " " in a else a for a in cmd)
