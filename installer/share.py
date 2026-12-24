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


def rows(kind=None):
    with open(HERE / "share-rows.csv", newline="", encoding="utf-8") as fh:
        out = list(csv.DictReader(fh))
    return [r for r in out if kind is None or r["kind"] == kind]


def setting(key):
    return next(r["value"] for r in rows("setting") if r["key"] == key)


def denied():
    return {r["key"] for r in rows("deny")}


def _normalize_path(path):
    raw = urllib.parse.unquote(path or "")
    collapsed = re.sub(r"/+", "/", raw)
    if not collapsed.startswith("/"):
        collapsed = "/" + collapsed
    norm = posixpath.normpath(collapsed)
    return "/" + norm.lstrip("/")


def is_denied(path):
    raw = path or ""
    norm = _normalize_path(raw)
    ds = denied()
    return any(
        cand == d or cand.startswith(d + "/")
        for cand in (raw, norm)
        for d in ds
    )


def opens():
    return [r["value"] for r in sorted(rows("opens"), key=lambda r: int(r["key"]))]


HOME_NETS = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "fc00::/7")]


def canonical_ip(addr):
    return str(ipaddress.ip_address(str(addr or "").strip()))


def home_net(addr, nets=None):
    """True for an address on a home or office network: 10.x, 172.16-31.x, 192.168.x or IPv6 ULA. Never loopback,
    never a public address, never link-local (169.254.x, which Windows hands out when the network is broken)."""
    try:
        ip = ipaddress.ip_address(str(addr or "").strip())
    except ValueError:
        return False
    return any(ip in n for n in (nets or HOME_NETS) if n.version == ip.version)


def host_header(bind, port):
    ip = ipaddress.ip_address(bind)
    return "[%s]:%d" % (ip, int(port)) if ip.version == 6 else "%s:%d" % (ip, int(port))


def lan_address(toward="192.168.0.1"):
    """This computer's address on the network that reaches `toward`. A UDP connect sends nothing."""
    try:
        fam = socket.AF_INET6 if ipaddress.ip_address(toward).version == 6 else socket.AF_INET
    except ValueError:
        fam = socket.AF_INET
    s = socket.socket(fam, socket.SOCK_DGRAM)
    try:
        s.connect((toward, 9))
        return s.getsockname()[0]
    except OSError:
        return ""
    finally:
        s.close()


def _valid_port(port):
    try:
        p = int(port)
    except (TypeError, ValueError):
        raise ValueError("port %r must be an integer between 1 and 65535" % (port,))
    if not (1 <= p <= 65535):
        raise ValueError("port %d must be between 1 and 65535" % p)
    return p


def validate_share(share, home_token="", allow_loopback=False):
    """Check every guard on a saved or planned share dict; return a canonicalized copy or raise ValueError."""
    if not isinstance(share, dict):
        raise ValueError("LAN view settings must be a mapping")
    try:
        ip_for = ipaddress.ip_address(str(share.get("for") or "").strip())
        ip_bind = ipaddress.ip_address(str(share.get("bind") or "").strip())
    except ValueError as e:
        raise ValueError("LAN view address is invalid: %s" % e)
    for label, ip in (("for", ip_for), ("bind", ip_bind)):
        ok_ip = home_net(str(ip)) or (allow_loopback and ip.is_loopback)
        if not ok_ip:
            raise ValueError("LAN view %s address %s isn't a home-network address" % (label, ip))
    if ip_for.version != ip_bind.version:
        raise ValueError("LAN view addresses must use the same IP version (%s vs %s)" % (ip_bind, ip_for))
    port = _valid_port(share.get("port"))
    token = share.get("token")
    min_len = int(setting("min_token_len"))
    if not isinstance(token, str) or len(token) < min_len or not TOKEN_RE.fullmatch(token):
        raise ValueError("LAN view pairing code is missing or too short (need at least %d characters)" % min_len)
    if home_token and secrets.compare_digest(token, home_token):
        raise ValueError("LAN view pairing code must be separate from Derpy Home's own code")
    return {"for": str(ip_for), "bind": str(ip_bind), "port": port, "token": token}


def plan(front_ip, bind=None, port=None):
    """The share to switch on: {for, bind, port, token}. Refuses anything that isn't one home-network address."""
    if not home_net(front_ip):
        raise SystemExit("%s isn't an address on a home network (10.x, 172.16-31.x or 192.168.x): the LAN view "
                         "only ever opens to one computer on your own network." % front_ip)
    front_ip = canonical_ip(front_ip)
    bind = bind or lan_address(front_ip)
    if not home_net(bind):
        raise SystemExit("This computer's address toward %s is %r, which isn't a home-network address, so the LAN "
                         "view stays off." % (front_ip, bind))
    bind = canonical_ip(bind)
    try:
        return validate_share({"for": front_ip, "bind": bind, "port": setting("port") if port is None else port,
                               "token": secrets.token_urlsafe(24)})
    except ValueError as e:
        raise SystemExit(str(e))


def url(share):
    return "http://%s/?t=%s" % (host_header(share["bind"], share["port"]), share["token"])


def offer_body(share, box):
    """What goes on the link for the front PC: where to look, for whom. 'off' retires it."""
    return "off" if not share else "url=%s for=%s box=%s" % (url(share), share["for"], box)


def validate_offer(offer, expected_box=None):
    """Validate a LAN view offer read from the link: strictly http://<home-net-ip>:<port>/?t=<token>."""
    if not isinstance(offer, dict):
        raise ValueError("LAN view offer is malformed")
    raw_url = offer.get("url") or ""
    raw_for = offer.get("for") or ""
    raw_box = offer.get("box") or ""
    if not raw_url or not raw_for or not raw_box:
        raise ValueError("LAN view offer is missing url, for, or box")
    if expected_box and raw_box != expected_box:
        raise ValueError("LAN view offer claims box %r, expected %r" % (raw_box, expected_box))
    if not home_net(raw_for):
        raise ValueError("LAN view offer target %r isn't a home-network address" % raw_for)
    u = urllib.parse.urlsplit(raw_url)
    if u.scheme != "http":
        raise ValueError("LAN view offer scheme must be http, not %r" % u.scheme)
    if u.username is not None or u.password is not None:
        raise ValueError("LAN view offer URL must not contain credentials")
    if not u.hostname or not home_net(u.hostname):
        raise ValueError("LAN view offer host %r isn't a home-network address" % u.hostname)
    try:
        port = _valid_port(u.port)
    except ValueError as e:
        raise ValueError("LAN view offer has an invalid port: %s" % e)
    if ipaddress.ip_address(u.hostname).version != ipaddress.ip_address(raw_for).version:
        raise ValueError("LAN view offer host and target IP versions do not match")
    if u.path not in ("", "/") or u.fragment:
        raise ValueError("LAN view offer URL must point only at Home's root")
    q = urllib.parse.parse_qs(u.query, keep_blank_values=True)
    toks = q.get("t") or []
    if set(q.keys()) != {"t"} or len(toks) != 1 or not TOKEN_RE.fullmatch(toks[0]):
        raise ValueError("LAN view offer URL is missing a valid pairing token")
    canon_for = canonical_ip(raw_for)
    canon_host = canonical_ip(u.hostname)
    return {"url": "http://%s/?t=%s" % (host_header(canon_host, port), toks[0]), "for": canon_for, "box": raw_box}


def parse_offer(body, expected_box=None):
    if not body or body.strip() == "off":
        return None
    raw = dict(p.split("=", 1) for p in body.split() if "=" in p)
    return validate_offer(raw, expected_box=expected_box)


def firewall_commands(share, on=True):
    """The Windows Defender Firewall commands (netsh, built in): one named rule, inbound TCP, this port, the front
    PC's address only, Private profile only. On always deletes any prior rule of that name first so stale IPs
    never stack; Off deletes the rule by its name."""
    name = setting("firewall_rule")
    delete_cmd = ["netsh", "advfirewall", "firewall", "delete", "rule", "name=%s" % name]
    if not on:
        return [delete_cmd]
    if not home_net(share.get("for")) or not home_net(share.get("bind")):
        raise ValueError("firewall rule requires home-network addresses")
    for_ip = canonical_ip(share["for"])
    bind_ip = canonical_ip(share["bind"])
    port = _valid_port(share.get("port"))
    add_cmd = ["netsh", "advfirewall", "firewall", "add", "rule", "name=%s" % name, "dir=in", "action=allow",
               "protocol=TCP", "localip=%s" % bind_ip, "localport=%d" % port,
               "remoteip=%s" % for_ip, "profile=%s" % setting("firewall_profile")]
    return [delete_cmd, add_cmd]


def apply_firewall(share, on=True, run=subprocess.run):
    """Returns (done, the commands). Not done = no administrator here: the person runs them in an admin window."""
    cmds = firewall_commands(share, on)
    if sys.platform != "win32":
        return True, []          # Mac/Linux: no firewall rule is ours to add; the address check still holds
    done = True
    for c in cmds:
        r = run(c, capture_output=True, text=True)
        is_del = len(c) >= 4 and c[3] == "delete"
        out = (r.stdout or "") + (r.stderr or "")
        if r.returncode != 0 and not (is_del and "No rules match" in out):
            done = False
    return done, cmds


def quote(cmd):
    return " ".join('"%s"' % a if " " in a else a for a in cmd)
