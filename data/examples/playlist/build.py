#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Playlist and sample kits: the library's creator rows -> tables/ + holds.csv. Run: python build.py   (standard library only)

Unlike the other sets, nothing is fetched: the source is our own rows in modules/library/rows (creators, observations,
neighbour_checks, tracks), already gated there. Each track points at its creator's page; no audio is stored. Creators
who aren't featured stay in dim_creator with the reason, so a question like "why isn't Kenney in it?" has an answer."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "modules", "library"))
import exlib  # noqa: E402
import creators as CR  # noqa: E402


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("secs()", "code/fork/data/examples/playlist/build")
def secs(m):
    if not m:
        return ""
    a, b = m.split(":")
    return str(int(a) * 60 + int(b))


def main():
    book = CR.Book()
    bad = CR.check(book)
    if bad:
        raise SystemExit("library rows refused: %s" % bad[:3])
    H = exlib.Holds()
    p = CR.passes(book)
    dim = []
    for pas, cards in p.items():
        for c in cards:
            k = c.get("check") or {}
            dim.append({"creator": c["creator"], "name": c["name"], "kind": c["kind"], "size": c["size"], "licence": c["licence"],
                        "welcome": c["welcome"], "ai_ok": c["ai_ok"], "list": pas,
                        "love": "" if c["love"] is None else "%.2f" % c["love"],
                        "reach": "" if c["reach"] is None else "%d" % c["reach"],
                        "check_result": k.get("result", ""), "credit_line": c["credit_line"], "homepage": c["homepage"],
                        "support": c["support"], "why_not": c["why_not"]})
    dim.sort(key=lambda r: r["creator"])
    cr = {c["creator"] for c in book.creators}
    for t in CR.playlist(book):
        if t["creator"] not in cr:   # a composer long out of copyright: a creator row with no counts
            cr.add(t["creator"])
            dim.append({"creator": t["creator"], "name": t["credit"].split(",")[0].split(" (")[0], "kind": "music", "size": "solo",
                        "licence": t["licence"], "welcome": "public-domain", "ai_ok": "", "pass": "public-domain", "love": "",
                        "reach": "", "check_result": "", "credit_line": t["credit"], "homepage": "", "support": "",
                        "why_not": ""})
    tracks = []
    for t in CR.playlist(book):
        length = secs(t["length"])
        if not length and t["kind"] == "song":
            length = H.hold("fact_track", t["track"], "length_s", "", "HOLD-NOT-RECORDED", "the page we cite doesn't give a length")
        tracks.append({"track": t["track"], "creator": t["creator"], "title": t["title"], "kind": t["kind"], "set": t["set"],
                       "genre": t["genre"], "mood": t["mood"], "length_s": length, "licence": t["licence"], "page": t["page"],
                       "credit": t["credit"]})
    S = {s["signal"]: s for s in book.signals}
    obs = [{"observation": "O%03d" % i, "creator": o["creator"], "signal": o["signal"], "signal_kind": S[o["signal"]]["kind"],
            "value": o["value"], "source": o["source"], "observed_at": o["observed_at"]} for i, o in enumerate(book.obs, 1)]
    T = os.path.join(HERE, "tables")
    exlib.write(os.path.join(T, "dim_creator.csv"), list(dim[0]), dim)
    exlib.write(os.path.join(T, "fact_track.csv"), list(tracks[0]), tracks)
    exlib.write(os.path.join(T, "fact_observation.csv"), list(obs[0]), obs)
    exlib.write(os.path.join(HERE, "holds.csv"), ["table", "key", "field", "value", "code", "reason"], H.rows)
    print("dim_creator %d, fact_track %d, fact_observation %d, holds %d" % (len(dim), len(tracks), len(obs), len(H.rows)))


if __name__ == "__main__":
    main()
