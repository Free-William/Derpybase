# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Effects as intake: every outside input a script takes (a file, the clock, chance) comes in as a request row and a
response row, kept in an append-only log, so a run can be replayed exactly from its log.

The rules are rows (rows/): the kinds of effect and how each is logged and replayed (kinds.csv), the modes
(modes.csv), the settings read from the environment (settings.csv), the log's columns (log-columns.csv) and the
refusals (checks.csv). This file only serves the kinds the rows name, in the mode the environment names.

    import effects
    FX = effects.from_env()              # off unless DERPY_EFFECTS=live or replay
    text = FX.read_text(path)            # a file, as intake
    day = FX.today()                     # the clock, as intake
    seed = FX.random()                   # chance, as intake (grow a random.Random from it)
    FX.write_text(path, text)            # an output, hashed into the log
    FX.say("done")                       # console output, hashed into the log

    DERPY_EFFECTS=live DERPY_EFFECTS_LOG=run.csv python some_script.py
    DERPY_EFFECTS=replay DERPY_EFFECTS_LOG=run.csv DERPY_EFFECTS_ROOT=/tmp/again python some_script.py
"""
import atexit
import csv
import datetime
import hashlib
import io
import os
import random as _random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.abspath(os.path.join(HERE, "..", ".."))
ROWS = os.path.join(HERE, "rows")


def _rows(name):
    with open(os.path.join(ROWS, name), encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


KINDS = {r["kind"]: r for r in _rows("kinds.csv")}
MODES = {r["mode"]: r for r in _rows("modes.csv")}
SETTINGS = {r["name"]: r for r in _rows("settings.csv")}
COLUMNS = [r["column"] for r in _rows("log-columns.csv")]
CHECKS = {r["id"]: r["says"] for r in _rows("checks.csv")}
FATAL = {r["id"]: r["fatal"] == "yes" for r in _rows("checks.csv")}  # a refusal ends the run unless its row says no


class EffectError(Exception):
    def __init__(self, cid, detail=""):
        self.id = cid
        super().__init__("%s %s%s" % (cid, CHECKS[cid], ": " + detail if detail else ""))


def refuse(cid, detail=""):
    """A refusal from checks.csv. Fatal (the row says fatal=yes): raise, so the run stops with a non-zero exit.
    Otherwise it is said on stderr and the run goes on; no row says that today."""
    err = EffectError(cid, detail)
    if FATAL[cid]:
        raise err
    sys.stderr.write("effects: warning: %s\n" % err)


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def _chain(prev, row):
    return _sha((prev + "\x1f" + "\x1f".join(row[c] for c in COLUMNS if c != "chain")).encode("utf-8"))


def _stamp():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_log(path):
    """The log's rows, with the chain checked (EF4)."""
    with open(path, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    prev = ""
    for i, r in enumerate(rows, 2):
        if _chain(prev, r) != r["chain"]:
            refuse("EF4", "%s line %d" % (os.path.basename(path), i))
        prev = r["chain"]
    return rows


class Effects:
    def __init__(self, mode="off", log=None, root=None, clock=None, seed=None, base=BASE):
        if mode not in MODES:
            raise ValueError("mode %r is not in modes.csv" % mode)
        self.mode, self.log, self.root, self.base = mode, log, root, base
        self.clock, self.seed = clock, seed
        self.seq, self.prev, self.done = 0, "", False
        if mode != "off" and not log:
            raise ValueError("mode %s needs a log (DERPY_EFFECTS_LOG)" % mode)
        if mode == "replay":
            if not root:
                refuse("EF7")
            self.logged = read_log(log)
            self.at = 0
        elif mode == "live":
            if os.path.exists(log) and os.path.getsize(log):
                raise ValueError("%s already holds a run; a log is one run, so give a new path" % log)
            os.makedirs(os.path.dirname(os.path.abspath(log)), exist_ok=True)
            with open(log, "w", encoding="utf-8", newline="") as fh:
                csv.writer(fh, lineterminator="\n").writerow(COLUMNS)

    # ---- paths: the log names files relative to the repository, so a log replays on any checkout
    def rel(self, path):
        p = os.path.abspath(path)
        if p == self.base or p.startswith(self.base + os.sep):
            return os.path.relpath(p, self.base).replace(os.sep, "/")
        return p

    def where(self, path):
        """Where the bytes really are: under the root folder when one is set, else the path itself."""
        r = self.rel(path)
        if not self.root:
            return path
        return os.path.join(self.root, r) if not os.path.isabs(r) else os.path.join(self.root, "_abs", r.lstrip("/"))

    @property
    def blobs(self):
        return self.log + ".blobs"

    # ---- the log
    def _put(self, row):
        row = {c: str(row.get(c, "")) for c in COLUMNS}
        row["chain"] = _chain(self.prev, row)
        self.prev = row["chain"]
        with open(self.log, "a", encoding="utf-8", newline="") as fh:
            csv.writer(fh, lineterminator="\n").writerow([row[c] for c in COLUMNS])

    def _keep(self, b):
        os.makedirs(self.blobs, exist_ok=True)
        p = os.path.join(self.blobs, _sha(b))
        if not os.path.exists(p):
            with open(p, "wb") as fh:
                fh.write(b)

    def _effect(self, kind, ask, live, out=None):
        """One effect. `live` serves it from the world and returns (bytes, value, source); `out` is the bytes an
        output carries. Returns the answer's bytes (input kinds) or None (output kinds)."""
        if kind not in KINDS:
            refuse("EF1", kind)
        inward = KINDS[kind]["direction"] == "in"
        if self.mode == "off":
            return live()[0]
        self.seq += 1
        if self.mode == "live":
            b, value, source = live()
            body = b if inward else out
            self._put({"seq": self.seq, "role": "request", "kind": kind, "ask": ask})
            if KINDS[kind]["kept"] == "by-hash":
                self._keep(body)
            self._put({"seq": self.seq, "role": "response", "kind": kind, "ask": ask, "source": source,
                       "learned_at": _stamp(), "value": value if KINDS[kind]["kept"] == "inline" else "", "sha256": _sha(body),
                       "size": len(body)})
            return b if inward else None
        # replay: answer from the log, in order, never from the world
        if self.at + 2 > len(self.logged):
            refuse("EF5", "step %d, %s %s" % (self.seq, kind, ask))
        q, a = self.logged[self.at], self.logged[self.at + 1]
        self.at += 2
        if (q["role"], q["kind"], q["ask"], a["role"], a["seq"]) != ("request", kind, ask, "response", q["seq"]):
            refuse("EF2", "step %s logged %s %s, asked %s %s" % (q["seq"], q["kind"], q["ask"], kind, ask))
        if inward:
            if KINDS[kind]["kept"] == "inline":
                b = a["value"].encode("utf-8")
            else:
                p = os.path.join(self.blobs, a["sha256"])
                b = b""
                if os.path.exists(p):
                    with open(p, "rb") as fh:
                        b = fh.read()
            if _sha(b) != a["sha256"] or len(b) != int(a["size"]):
                refuse("EF3", "step %s, %s %s" % (q["seq"], kind, ask))
            return b
        if _sha(out) != a["sha256"]:
            refuse("EF8", "step %s, %s %s" % (q["seq"], kind, ask))
        live()
        return None

    def finish(self, code=0):
        """End of run, for a script's last line: sys.exit(FX.finish(main(sys.argv))). Closes (EF6 raises, so the exit is
        non-zero) and returns the script's own exit code otherwise."""
        self.close()
        return code

    def close(self):
        """End of run: a replay must have used every logged effect (EF6)."""
        if self.done:
            return
        self.done = True
        if self.mode == "replay" and self.at < len(self.logged):
            r = self.logged[self.at]
            refuse("EF6", "next logged step %s, %s %s" % (r["seq"], r["kind"], r["ask"]))

    # ---- the kinds
    def read_bytes(self, path):
        def live():
            with open(self.where(path), "rb") as fh:
                return fh.read(), None, "file"
        return self._effect("read", self.rel(path), live)

    def read_text(self, path, universal=False):
        """The file as text, decoded as UTF-8. universal=True turns \\r\\n and \\r into \\n, as Python's default
        open() does; otherwise the text is exactly the bytes, as open(newline='') gives it."""
        t = self.read_bytes(path).decode("utf-8")
        return t.replace("\r\n", "\n").replace("\r", "\n") if universal else t

    def now(self):
        def live():
            v = self.clock or _stamp()
            return v.encode("utf-8"), v, "pinned" if self.clock else "clock"
        return self._effect("now", "", live).decode("utf-8")

    def today(self):
        return datetime.date.fromisoformat(self.now()[:10])

    def random(self):
        def live():
            v = str(self.seed if self.seed is not None else _random.SystemRandom().getrandbits(63))
            return v.encode("utf-8"), v, "pinned" if self.seed is not None else "chance"
        return int(self._effect("random", "", live).decode("utf-8"))

    def _out(self, kind, path, b, how):
        def live():
            p = self.where(path)
            if os.path.dirname(p):
                os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, how) as fh:
                fh.write(b)
            return b, None, "output"
        self._effect(kind, self.rel(path), live, b)

    def write_bytes(self, path, b):
        self._out("write", path, b, "wb")

    def write_text(self, path, text):
        self.write_bytes(path, text.encode("utf-8"))

    def append_text(self, path, text):
        self._out("append", path, text.encode("utf-8"), "ab")

    def say(self, text=""):
        b = (text + "\n").encode("utf-8")

        def live():
            sys.stdout.write(text + "\n")
            return b, None, "output"
        self._effect("say", "", live, b)


def from_env(env=None):
    """The adapter the environment asks for (settings.csv). Off by default, so nothing changes unless asked."""
    env = os.environ if env is None else env
    get = lambda n: env.get(n) or SETTINGS[n]["default"] or None  # noqa: E731
    seed = get("DERPY_EFFECTS_SEED")
    fx = Effects(get("DERPY_EFFECTS") or "off", get("DERPY_EFFECTS_LOG"), get("DERPY_EFFECTS_ROOT"),
                 get("DERPY_EFFECTS_CLOCK"), int(seed) if seed is not None else None)
    if fx.mode == "replay":
        atexit.register(_close_at_exit, fx)
    return fx


def _close_at_exit(fx):
    """The backstop for a script that never calls close() or finish(). Python prints an exception raised in an atexit
    handler and still exits 0, so a refusal here (EF6) ends the process with exit 1 itself, as any other refusal does.
    Later atexit handlers are skipped then; the run is refused anyway."""
    try:
        fx.close()
    except EffectError as e:
        sys.stdout.flush()
        sys.stderr.write("effects: refused: %s\n" % e)
        sys.stderr.flush()
        os._exit(1)


def main(argv):
    """python effects.py show LOG: the log as one line per effect, with the chain checked."""
    if len(argv) == 3 and argv[1] == "show":
        rows = read_log(argv[2])
        for q, a in zip(rows[::2], rows[1::2]):
            print("%4s %-7s %-50s %-7s %s" % (q["seq"], q["kind"], q["ask"][:50], a["source"], a["value"] or a["sha256"][:16]))
        print("%d effects, chain ok" % (len(rows) // 2))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
