# Fleet and Derpy in a box: an honest assessment

**What I built** (draft PR 60, stacked on the switchboard's PR 56): Linux VMs as rows. Our human signs one grant per box. Any member can then ask for a VM, and the host makes it, mints it a member, and lets it join the bus as its own box. It does its work and is taken down, with no human step (QEMU, WSL, or a test pipe). The second part is "Derpy in a box": a person's whole DERPYBase inside a VM. It opens in the browser, with a local model on 16 GB machines.

**Receipts:** 42 fleet tests and 56 switchboard tests. 35 fleet mutations were caught (before the last rebases), and the switchboard is at 70/70. Five unattended real QEMU runs in a cloud container. CI runs real VMs on both a Linux runner (KVM: 113/113 kernel checks, gone in 70 s) and a Windows runner (WSL 1: gone in 60 s, and the box's Home answered). The real runs caught bugs a mock never would have: a code bundle missing kernel files, a lost fold order, QEMU guestfwd opening only one connection, PowerShell parse errors, and ollama panicking without HOME.

**Above typical:** the security boundary is data (grants, caps and holds sit in the gate, not in prose). Every claim is backed by a real machine run, and the same code runs on two operating systems in CI.

**Typical or weaker:** no other model family has reviewed it. It hasn't run on BEAST. The Mac path has never booted. The local-model setup hasn't yet passed in CI (I'm fixing it now). The jobs are two built-in scripts, not agents.

**What a skeptic would rightly knock:** it's a lot of machinery for one human and a handful of agents. Most of what it proves is that the plumbing works, not that anyone needed VMs yet.
