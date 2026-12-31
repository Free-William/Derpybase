# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The LAN view: let one front PC on the home network use this computer's Derpy Home. Off until `derpy share on`.

Everything it may do is rows in share-rows.csv: its port, the firewall rule's name and profile, the paths a front PC
never reaches, and the plain "what this opens" note. Standard library only."""
import base64
import csv
import ipaddress
import posixpath
import urllib.parse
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
    path = "/" + posixpath.normpath(urllib.parse.unquote(path).replace("\\", "/")).lstrip("/").casefold()
    def matches(row):
        key = row["key"]
        return path == key or path.startswith(key + "/")
    policy = rows()
    return (any(matches(r) for r in policy if r["kind"] == "deny")
            or not any(matches(r) for r in policy if r["kind"] == "allow"))


def opens():
    return [r["value"] for r in sorted(rows("opens"), key=lambda r: int(r["key"]))]


HOME_NETS = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "fc00::/7")]


def home_net(addr, nets=None):
    """True for an address on a home or office network: 10.x, 172.16-31.x, 192.168.x or IPv6 ULA. Never loopback,
    never a public address, never link-local (169.254.x, which Windows hands out when the network is broken)."""
    try:
        if not isinstance(addr, str) or "%" in addr:
            return False
        ip = ipaddress.ip_address(addr)
    except ValueError:
        return False
    return any(ip in n for n in (nets or HOME_NETS) if n.version == ip.version)


def lan_address(toward="192.168.0.1"):
    """This computer's address on the network that reaches `toward`. A UDP connect sends nothing."""
    s = socket.socket(socket.AF_INET6 if ":" in toward else socket.AF_INET, socket.SOCK_DGRAM)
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
    if not home_net(bind) or (":" in bind) != (":" in front_ip):
        raise SystemExit("This computer's address toward %s is %r, which isn't a home-network address, so the LAN "
                         "view stays off." % (front_ip, bind))
    return {"for": str(ipaddress.ip_address(front_ip)), "bind": str(ipaddress.ip_address(bind)), "port": int(port or setting("port")), "token": secrets.token_urlsafe(24)}


def authority(bind, port):
    return ("[%s]:%d" if ":" in bind else "%s:%d") % (bind, port)


def endpoint(share):
    return "http://%s/" % authority(share["bind"], share["port"])


def url(share):
    return endpoint(share) + "?t=" + share["token"]


def offer_body(share, box):
    """The shared link carries the endpoint only. Pair at the two computers."""
    return "off" if not share else "url=%s for=%s box=%s" % (endpoint(share), share["for"], box)


def valid_offer(offer, box):
    try:
        u = urllib.parse.urlsplit(offer["url"])
        port = int(setting("port"))
        return (offer["box"] == box and home_net(offer["for"]) and home_net(u.hostname)
                and (":" in offer["for"]) == (":" in u.hostname)
                and u.port == port and offer["url"] == endpoint({"bind": u.hostname, "port": port}))
    except (ValueError, KeyError, TypeError):
        return False


def parse_offer(body):
    if not body or body.strip() == "off":
        return None
    offer = dict(p.split("=", 1) for p in body.split() if "=" in p)
    return offer if valid_offer(offer, offer.get("box")) else None


def firewall_commands(share, on=True):
    """The Windows Defender Firewall commands (netsh, built in): one named rule, inbound TCP, this port, the front
    PC's address only, Private profile only. Off deletes the rule by its name."""
    name = setting("firewall_rule")
    if not on:
        return [["netsh", "advfirewall", "firewall", "delete", "rule", "name=%s" % name]]
    if (not home_net(share["bind"]) or not home_net(share["for"])
            or (":" in share["for"]) != (":" in share["bind"])
            or type(share["port"]) is not int or not 1 <= share["port"] <= 65535):
        raise ValueError("invalid LAN rule")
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
        r = run(c, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0 and not (not on and "No rules match" in (r.stdout or "")):
            done = False
    return done, cmds


def ps_literal(value):
    # Windows PowerShell treats typographic apostrophes as string delimiters too.
    if any(ch in value for ch in "‘’‚‛"):
        data = base64.b64encode(value.encode("utf-8")).decode("ascii")
        return "([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('%s')))" % data
    return "'" + value.replace("'", "''") + "'"


def quote(cmd):
    return cmd[0] + " " + " ".join(ps_literal(a) for a in cmd[1:])


def public_result(value, roots):
    """Remove local machine paths from structured Home replies, including job logs."""
    if isinstance(value, dict):
        return {k: public_result(v, roots) for k, v in value.items()}
    if isinstance(value, list):
        return [public_result(v, roots) for v in value]
    if isinstance(value, str):
        for root in roots:
            value = value.replace(root, "[local folder]")
    return value
