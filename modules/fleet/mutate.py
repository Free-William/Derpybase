# SPDX-License-Identifier: Apache-2.0
"""Deliberate breaks: each must fail test_fleet. Run: python mutate.py
The switchboard's own gates have their own list in modules/switchboard/mutate.py; these are the fleet's: the
grant and VM rules in switchboard.py, the host's loop, the door the VMs hand files through, and the agent."""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
S = "../switchboard/switchboard.py"
F = "fleet.py"
A = "agent.py"
M = [
    # the gate: grants, requests, minting
    (S, '        return "only our human writes grants: a grant is a security sign-off"', '        return None'),
    (S, '            if grants(ents, box=host, grantee=me):\n                return None', '            if True:\n                return None'),
    (S, '        if not ent.startswith("vm:%s/" % writer):', '        if False:'),
    (S, '        if cur and attr in VM_FIXED and value != cur.get(attr):', '        if False:'),
    (S, '            if not g:\n                return "no grant from our human', '            if False:\n                return "no grant from our human'),
    (S, '            if new.get("provider") not in (g[0].get("providers") or "").split("|"):', '            if False:'),
    (S, '        if at is not None and e.get("expires") and utc(at)[:10] > e["expires"]:', '        if False:'),
    (S, '        if g.get("prefix") and eid.startswith(g["prefix"]) and len(eid) > len(g["prefix"]):', '        if g.get("prefix"):'),
    (S, '        if attr not in MINT[kind]:', '        if False:'),
    (S, '        if kind == "member" and attr == "family" and value != "tool":', '        if False:'),
    (S, '        if kind == "member" and attr == "box" and value != "box:" + eid:', '        if False:'),
    (S, '        if kind == "member" and attr == "home" and value != g.get("home", ""):', '        if False:'),
    (S, '            if len(up) >= int(g.get("max_vms") or 0):', '            if False:'),
    (S, '    if kind in MINT and not (kind == "member" and ent in ents and ents[ent].get("family") != "tool"):',
     '    if kind in MINT:'),
    # the caps
    (S, '        if n + 1 > int(g.get("max_vms") or 0):', '        if False:'),
    (S, '        elif cpus + c > int(g.get("max_cpus") or 0):', '        elif False:'),
    (S, '        elif mem + m > int(g.get("max_mem_mb") or 0):', '        elif False:'),
    (S, '            taken[g["box"]] = [n + 1, cpus + c, mem + m]', '            pass'),
    (S, 'return e.get("kind") == "vm" and e.get("want") != "gone" and e.get("state") not in ("gone", "failed")',
     'return e.get("kind") == "vm"'),
    # the host's loop
    (F, '            if e.get("ttl_hours") and t - asked > float(e["ttl_hours"]) * 3600:', '            if False:'),
    (F, '                    if member and ents.get("member:" + member, {}).get("writer") == "yes":\n                        rows.append(("member:" + member, "writer", "no", "observed"))\n                    report["did"].append("took down "',
     '                    if False:\n                        rows.append(("member:" + member, "writer", "no", "observed"))\n                    report["did"].append("took down "'),
    (F, '        nxt = (minted[-1] if minted else 0) + 1', '        nxt = 1'),
    (F, '                    if seen == "running":\n                        p.stop(member)', '                    if False:\n                        p.stop(member)'),
    (F, '                    if seen == "stopped":\n                        p.start(member)', '                    if False:\n                        p.start(member)'),
    (F, '                raise RuntimeError("the VM is gone from %s; ask for a new one" % e["host"])', '                continue'),
    (F, '            if prov not in BUILT:', '            if False:'),
    # the door and the image pin
    (F, '        if m.group(1) != member:', '        if False:'),
    (F, '        if sb.sha(data)[:12] != m.group(3):\n            return "the file', '        if False:\n            return "the file'),
    (F, '        if not member or parts[0] != "bus" or len(parts) != 2:', '        if parts[0] != "bus" or len(parts) != 2:'),
    (F, '        if not self._member():\n            return self._send(403)', '        if False:\n            return self._send(403)'),
    (F, '            if h.hexdigest() != img["sha256"]:', '            if False:'),
    (F, '              "kernel/durability.py", ', '              '),
    (F, ', "id": e["id"]})', '})'),
    # the agent
    (A, '        if e.get("kind") == "work" and e.get("status") == "open" and e.get("needs_box") in (box, mine_vm):',
     '        if e.get("kind") == "work" and e.get("status") == "open":'),
    (A, '            if m and m.group(1) == writer and name not in listed:', '            if m and name not in listed:'),
]


def suite():
    tests = ["test_fleet.Grants", "test_fleet.Caps", "test_fleet.Scope", "test_fleet.Minting", "test_fleet.Loop",
             "test_fleet.Door", "test_fleet.Images"]
    return subprocess.run([sys.executable, "-W", "ignore", "-m", "unittest"] + tests, capture_output=True,
                          text=True, cwd=HERE, timeout=1200)


if __name__ == "__main__":
    base = suite()
    if base.returncode != 0:   # a mutation only counts as caught against a suite that passes unmutated
        sys.exit("the unmutated suite fails, so no mutation can be judged:\n" + base.stderr[-2000:])
    only = sys.argv[1:]   # optional: run only mutations whose text contains one of these
    todo = [m for m in M if not only or any(o in m[1] for o in only)]
    caught = 0
    for f, old, new in todo:
        p = os.path.join(HERE, f)
        src = open(p, encoding="utf-8").read()
        assert src.count(old) == 1, (f, old)
        shutil.copy(p, p + ".bak")
        open(p, "w", encoding="utf-8").write(src.replace(old, new))
        try:
            r = suite()
        finally:
            shutil.move(p + ".bak", p)
        ok = r.returncode != 0
        caught += ok
        print("CAUGHT " if ok else "MISSED ", f, old[:80].replace("\n", " "), flush=True)
    print("%d of %d mutations caught" % (caught, len(todo)))
    sys.exit(0 if caught == len(todo) else 1)
