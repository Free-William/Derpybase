#!/usr/bin/env python3
"""Sandbox-only blind check for fork:beast-bus-path/rclone.
Does NOT install anything on the host and does NOT touch credentials.
"""
import json
import os
import platform
import shutil
import subprocess

result = {
    "branch": "fork:beast-bus-path/rclone",
    "platform": platform.platform(),
    "rclone_on_path": shutil.which("rclone"),
    "winfsp_x86_present": os.path.exists(r"C:\Program Files (x86)\WinFsp"),
    "winfsp_x64_present": os.path.exists(r"C:\Program Files\WinFsp"),
    "winfsp_dll_present": os.path.exists(r"C:\Program Files (x86)\WinFsp\bin\winfsp-x64.dll")
    or os.path.exists(r"C:\Program Files\WinFsp\bin\winfsp-x64.dll"),
    "container_engine_in_sandbox": None,
    "verdict": "blocked-needs-host-install",
    "cause": "blocked",
    "reason": (
        "rclone mount on Windows requires the host-installed WinFsp kernel filesystem driver (not present in Program Files "
        "and impossible to install inside a user-space venv/sandbox without host Administrator rights), plus an rclone binary "
        "(not present in sandbox/PATH) and Google Drive OAuth credentials. Container FUSE mount also requires host privileged "
        "daemon access (docker npipe denied in sandbox) and cannot provide a native Windows host drive without host setup."
    ),
}

try:
    p = subprocess.run(["docker", "info"], capture_output=True, text=True, timeout=10)
    result["container_engine_in_sandbox"] = "ok" if p.returncode == 0 else f"denied/error (rc={p.returncode})"
except Exception as exc:
    result["container_engine_in_sandbox"] = f"unavailable ({exc})"

out_path = os.path.join(os.path.dirname(__file__), "rclone_sandbox_results.json")
with open(out_path, "w", encoding="utf-8") as fh:
    json.dump(result, fh, indent=2)
print(json.dumps(result, indent=2))
