# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The LAN view: let one front PC on the home network use this computer's Derpy Home. Off until `derpy share on`.

Everything it may do is rows in share-rows.csv: its port, the firewall rule's name and profile, the paths a front PC
never reaches, and the plain "what this opens" note. Standard library only."""
import csv
import ipaddress
import secrets
import socket
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def rows(kind=None):
    with open(HERE / "share-rows.csv", newline="", encoding="utf-8") as fh:
        out = list(csv.DictReader(fh))
    return [r for r in out if kind is None or r["kind"] == kind]


def setting(key):
    return next(r["value"] for r in rows("setting") if r["key"] == key)


def denied():
    return {r["key"] for r in rows("deny")}


def is_denied(path):
    return any(path == d or path.startswith(d + "/") for d in denied())


def opens():
    return [r["value"] for r in sorted(rows("opens"), key=lambda r: int(r["key"]))]


HOME_NETS = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "fc00::/7")]


def home_net(addr, nets=None):
    """True for an address on a home or office network: 10.x, 172.16-31.x, 192.168.x or IPv6 ULA. Never loopback,
    never a public address, never link-local (169.254.x, which Windows hands out when the network is broken)."""
    try:
        ip = ipaddress.ip_address(addr)
    except ValueError:
        return False
    return any(ip in n for n in (nets or HOME_NETS) if n.version == ip.version)


def lan_address(toward="192.168.0.1"):
    """This computer's address on the network that reaches `toward`. A UDP connect sends nothing."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect((toward, 9))
        return s.getsockname()[0]
    except OSError:
        return ""
    finally:
        s.close()


def plan(front_ip, bind=None, port=None):
    """The share to switch on: {for, bind, port, token}. Refuses anything that isn't one home-network address."""
    if not home_net(front_ip):
        raise SystemExit("%s isn't an address on a home network (10.x, 172.16-31.x or 192.168.x): the LAN view "
                         "only ever opens to one computer on your own network." % front_ip)
    bind = bind or lan_address(front_ip)
    if not home_net(bind):
        raise SystemExit("This computer's address toward %s is %r, which isn't a home-network address, so the LAN "
                         "view stays off." % (front_ip, bind))
    return {"for": front_ip, "bind": bind, "port": int(port or setting("port")), "token": secrets.token_urlsafe(24)}


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("url()", "code/fork/installer/share")
def url(share):
    return "http://%s:%d/?t=%s" % (share["bind"], share["port"], share["token"])


@_dfork.said("offer_body()", "code/fork/installer/share")
def offer_body(share, box):
    """What goes on the link for the front PC: where to look, for whom. 'off' retires it."""
    return "off" if not share else "url=%s for=%s box=%s" % (url(share), share["for"], box)


def parse_offer(body):
    if not body or body.strip() == "off":
        return None
    return dict(p.split("=", 1) for p in body.split() if "=" in p)


def firewall_commands(share, on=True):
    """The Windows Defender Firewall commands (netsh, built in): one named rule, inbound TCP, this port, the front
    PC's address only, Private profile only. Off deletes the rule by its name."""
    name = setting("firewall_rule")
    if not on:
        return [["netsh", "advfirewall", "firewall", "delete", "rule", "name=%s" % name]]
    return [["netsh", "advfirewall", "firewall", "add", "rule", "name=%s" % name, "dir=in", "action=allow",
             "protocol=TCP", "localip=%s" % share["bind"], "localport=%d" % share["port"],
             "remoteip=%s" % share["for"], "profile=%s" % setting("firewall_profile")]]


def apply_firewall(share, on=True, run=subprocess.run):
    """Returns (done, the commands). Not done = no administrator here: the person runs them in an admin window."""
    cmds = firewall_commands(share, on)
    if sys.platform != "win32":
        return True, []          # Mac/Linux: no firewall rule is ours to add; the address check still holds
    done = True
    for c in cmds:
        r = run(c, capture_output=True, text=True)
        if r.returncode != 0 and not (not on and "No rules match" in (r.stdout or "")):
            done = False
    return done, cmds


def quote(cmd):
    return " ".join('"%s"' % a if " " in a else a for a in cmd)
