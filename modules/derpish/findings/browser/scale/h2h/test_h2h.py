# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks the head-to-head kit at scale 1: export the answer key, start server.py, walk the zoom in both takes
(zoom_bench.js, reduced motion and full motion) and require every level to match truth.json.  Needs duckdb, node and
playwright; tableauhyperapi only if it's installed (the .hyper is skipped otherwise)."""
import os
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def main():
    tmp = tempfile.mkdtemp(prefix="h2h-")
    env = dict(os.environ, H2H_DB_DIR=tmp)
    try:
        import tableauhyperapi  # noqa: F401
        hyper = []
    except ImportError:
        hyper = ["--no-hyper"]
    subprocess.run([sys.executable, os.path.join(HERE, "export_h2h.py"), tmp, "1"] + hyper, check=True, env=env)
    port = free_port()
    srv = subprocess.Popen([sys.executable, os.path.join(HERE, "server.py"), os.path.join(tmp, "scale-1.duckdb"), str(port)],
                           stdout=subprocess.PIPE, text=True)
    try:
        while "ready" not in srv.stdout.readline():
            time.sleep(.1)
        time.sleep(.5)
        for take in "AB":
            for calm in ("1", ""):
                subprocess.run(["node", os.path.join(HERE, "zoom_bench.js"), "http://127.0.0.1:%d/" % port,
                                os.path.join(tmp, "1", "truth.json"), os.path.join(tmp, "zoom-%s%s.json" % (take, calm)), take],
                               check=True, env=dict(env, CALM=calm))
    finally:
        srv.terminate()
    print("ok: zoom path matches the answer key in both takes, with and without motion")


if __name__ == "__main__":
    main()
