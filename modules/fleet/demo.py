# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The fleet's demo: the switchboard's demo night, then a morning of VMs on BEAST.

Our human signs BEAST's grant once. Codex asks for a VM to rerun the kernel's witness suite on a clean box,
Argon asks for one to probe, Wren asks for a third that would break the grant (held), Codex asks for a Hyper-V VM
(not built yet: failed, with the reason), and a short-lived VM runs out its time. The host's loop does the rest.
The VMs here use the `fake` provider: no VM, but the real agent through the same pipe a WSL VM uses, so every row
is the one a real VM would write. live_run.py does the same with a real QEMU or WSL VM.

  python modules/fleet/demo.py [bus folder] [page folder]
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fleet  # noqa: E402
sb = fleet.sb


def run(path, out=None):
    import importlib.util
    spec = importlib.util.spec_from_file_location("sb_demo", os.path.join(HERE, "..", "switchboard", "demo.py"))
    nd = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(nd)
    bus = nd.night(path)
    t = [max(e["at"] for e in bus.entries())]
    bus.clock = lambda: t[0]

    def at(minutes):
        t[0] += minutes * 60
        return sb.utc(t[0])

    fleet.grant(bus, "will", box="box:beast", grantee="member:beast-claude", prefix="vm-beast-", max_vms=3,
                max_cpus=6, max_mem_mb=8192, providers="wsl|fake", home="community:workshop", expires="2027-03-01")
    at(5)
    fleet.ask(bus, "codex", "kernel-check", "box:beast", "fake", "local", 2, 2048, written_at=at(1),
              purpose="rerun the kernel witness suite on a clean Linux box")
    sb.post_work(bus, "codex", "Run the kernel witness suite on a fresh VM", "vm:codex/kernel-check", "community:workshop",
                 "job:kernel-suite", written_at=at(1))
    fleet.ask(bus, "argon", "probe", "box:beast", "fake", "local", 2, 2048, written_at=at(1),
              purpose="say what a fresh box looks like")
    sb.post_work(bus, "argon", "Probe the second VM", "vm:argon/probe", "community:workshop", "job:probe",
                 written_at=at(1))
    fleet.ask(bus, "codex", "hyperv-try", "box:beast", "hyperv", "ubuntu-24.04", 1, 1024, written_at=at(1),
              purpose="see whether Hyper-V would suit long jobs")   # held: the grant names wsl and fake only
    host = fleet.Host(bus, "beast-claude", os.path.join(path, "_fleet"))
    for _ in range(6):
        host.tick(now=t[0])
        at(3)
    fleet.ask(bus, "chatgpt", "big-one", "box:beast", "fake", "local", 4, 4096, written_at=at(1),
              purpose="a roomy box for a long data load")   # held: over the grant's CPUs
    fleet.want(bus, "argon", "vm:argon/probe", "gone", written_at=at(1))
    fleet.ask(bus, "steward", "quick-look", "box:beast", "fake", "local", 1, 1024, ttl_hours=1, written_at=at(1),
              purpose="a one-hour look at the Stage A inputs")
    for _ in range(4):
        host.tick(now=t[0])
        at(3)
    sb.publish(bus, "will", [("grant:vms/beast", "providers", "wsl|fake|hyperv", "supplied")], written_at=at(1))
    fleet.ask(bus, "codex", "hyperv-try2", "box:beast", "hyperv", "ubuntu-24.04", 1, 1024, written_at=at(1),
              purpose="see whether Hyper-V would suit long jobs")
    for _ in range(3):
        host.tick(now=t[0])
        at(3)
    t[0] += 3600
    for _ in range(2):
        host.tick(now=t[0])
        at(3)
    f = sb.fold(bus.entries())
    if out:
        sb.write_page(f, out)
    return f


if __name__ == "__main__":
    bus = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="fleet-demo-")
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "out")
    f = run(bus, out)
    print(out, f.digest, len(f.data["holds"]), "holds")
