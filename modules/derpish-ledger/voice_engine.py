#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY (Antigravity / Gemini P35 Voice Addendum Fork), 2026-12-16.
"""Row-driven Derpish Critter/Naive-Alien Voice Engine & Hard-Case Speech Acts.

Designed for Will's 2026-12-16 Common Tongue / Derpish voice addendum (cloud/131):
- Competing voices defined purely in CSV rows (rows/voice_grammar.csv, rows/voice_skins.csv,
  rows/voice_speech_acts.csv, rows/voice_hard_cases.csv).
- Fork V-A (conventional): `blunt_plain` — clean terse manual voice.
- Fork V-B (unconventional): `derpling` — adorable weird-critter / naive-alien direct-row voice
  with 100% monotonic left-to-right argument order, spatial `(my pocket has: v)` scope tags,
  alarm-first `HOLD-PAWS!` holds, and structural skins immune to literal-substring corruption.
- Full bijective round-trip on all 38 Derpish core verbs + all 8 Brilliance hard-case speech acts
  (refusal/OUT_OF_SCOPE, missing/NOT_RECORDED, held value, ambiguous readings with witness,
  executable tricky join with fan-out + lonely row + orphan hold, late fix cascade, disagree, inferred).
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROWS = HERE / "rows"

# Standalone sample subset (real PR 362 programs across healthcare, business, music/groovy, games)
# used when no external PR 362 checkout path is passed, so tests stay 100% self-contained.
BUILTIN_PROGRAMS = [
    {
        "program": "last covered day",
        "scope": "healthcare/heronwood/eligibility",
        "takes": "it",
        "context": {
            "end field": "span_end_exclusive",
            "open ends": "9999-12-31",
            "date form": "iso",
            "window end": "2025-06-30",
        },
        "steps": [
            {"step": "1", "name": "end text", "word": "field", "args": "it|@end field"},
            {"step": "2", "name": "open", "word": "is one of", "args": "end text|@open ends"},
            {"step": "3", "name": "first day not covered", "word": "read date", "args": "end text|@date form"},
            {"step": "4", "name": "end day", "word": "day before", "args": "first day not covered"},
            {"step": "5", "name": "answer", "word": "either", "args": "open|@window end|end day"},
        ],
    },
    {
        "program": "families served",
        "scope": "business/food pantry",
        "takes": "state",
        "context": {"families per hour": "15"},
        "steps": [
            {"step": "1", "name": "hours", "word": "field", "args": 'state|"hours"'},
            {"step": "2", "name": "boxes", "word": "field", "args": 'state|"boxes"'},
            {"step": "3", "name": "room", "word": "times", "args": "hours|@families per hour"},
            {"step": "4", "name": "answer", "word": "smaller of", "args": "boxes|room"},
        ],
    },
    {
        "program": "goes to",
        "scope": "music/groovy",
        "takes": "channel",
        "context": {"drum kinds": "kick, snare, hats"},
        "steps": [
            {"step": "1", "name": "kind", "word": "field", "args": 'channel|"kind"'},
            {"step": "2", "name": "drum", "word": "is one of", "args": "kind|@drum kinds"},
            {"step": "3", "name": "answer", "word": "either", "args": 'drum|"drums"|"master"'},
        ],
    },
    {
        "program": "line days and money",
        "scope": "healthcare/bluebonnet/claim lines",
        "takes": "line",
        "context": {
            "start field": "svc_from",
            "end field": "svc_to",
            "money field": "paid_amt",
            "date form": "iso",
        },
        "steps": [
            {"step": "1", "name": "from text", "word": "field", "args": "line|@start field"},
            {"step": "2", "name": "to text", "word": "field", "args": "line|@end field"},
            {"step": "3", "name": "from", "word": "read date", "args": "from text|@date form"},
            {"step": "4", "name": "to", "word": "read date", "args": "to text|@date form"},
            {"step": "5", "name": "backwards", "word": "is before", "args": "to|from"},
            {"step": "6", "name": "raw cents", "word": "field", "args": "line|@money field"},
            {"step": "7", "name": "cents", "word": "read cents", "args": "raw cents"},
            {"step": "8", "name": "amount", "word": "held when", "args": 'backwards|cents|"last day before first day"'},
        ],
    },
    {
        "program": "came by ambulance",
        "scope": "healthcare/returns/any leg",
        "takes": "visit",
        "context": {"ambulance word": "ambulance"},
        "steps": [
            {"step": "1", "name": "intake", "word": "field", "args": 'visit|"intake"'},
            {"step": "2", "name": "at desk", "word": "is", "args": "intake|@ambulance word"},
            {"step": "3", "name": "earlier", "word": "field", "args": 'visit|"earlier leg"'},
            {"step": "4", "name": "before desk", "word": "is", "args": "earlier|@ambulance word"},
            {"step": "5", "name": "answer", "word": "either", "args": "at desk|at desk|before desk"},
        ],
    },
    {
        "program": "main route",
        "scope": "music/groovy",
        "takes": "channel",
        "context": {},
        "subprograms": {"goes to": ["channel"]},
        "steps": [
            {"step": "1", "name": "name", "word": "field", "args": 'channel|"channel"'},
            {"step": "2", "name": "target", "word": "goes to", "args": "channel"},
            {"step": "3", "name": "r1", "word": "new row", "args": '"from"|name'},
            {"step": "4", "name": "r2", "word": "with", "args": 'r1|"to"|target'},
            {"step": "5", "name": "r3", "word": "with", "args": 'r2|"kind"|"main"'},
            {"step": "6", "name": "answer", "word": "with", "args": 'r3|"amount"|1'},
        ],
    },
]


def _read_csv(path: Path) -> list[dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


class VoicePack:
    def __init__(self, rows_dir: Path = ROWS):
        self.rows_dir = Path(rows_dir)
        self.grammar: dict[tuple[str, str], dict[str, str]] = {}
        for r in _read_csv(self.rows_dir / "voice_grammar.csv"):
            self.grammar[(r["voice"], r["word"])] = r
        self.voices = sorted({v for v, _ in self.grammar})
        self.skins = {r["skin"]: r for r in _read_csv(self.rows_dir / "voice_skins.csv")}
        self.speech_acts: dict[tuple[str, str], dict[str, str]] = {}
        for r in _read_csv(self.rows_dir / "voice_speech_acts.csv"):
            self.speech_acts[(r["voice"], r["act_kind"])] = r
        self.hard_cases = _read_csv(self.rows_dir / "voice_hard_cases.csv")

    def mark(self, voice: str, tag: str) -> str:
        return self.grammar[(voice, tag)]["says"]

    def core_words(self, voice: str) -> list[str]:
        return [w for (v, w) in self.grammar if v == voice and not w.startswith("@")]

    def check_uniqueness(self, voice: str) -> list[str]:
        """T7-equivalent uniqueness: no two core verbs in a voice share the same sentence skeleton."""
        seen: dict[str, str] = {}
        dupes: list[str] = []
        for w in self.core_words(voice):
            skel = re.sub(r"\{\d+\}", "{}", self.grammar[(voice, w)]["says"])
            if skel in seen:
                dupes.append(f"{voice}: {w!r} collides with {seen[skel]!r} ({skel!r})")
            seen[skel] = w
        return dupes

    def monotonic_order_stats(self, voice: str) -> dict[str, Any]:
        """Count how many multi-arg core verbs keep strict left-to-right {1}..{2}..{3} order."""
        total = 0
        monotonic = 0
        swapped: list[str] = []
        for w in self.core_words(voice):
            order = [int(x) for x in re.findall(r"\{(\d+)\}", self.grammar[(voice, w)]["says"])]
            total += 1
            if order == sorted(order):
                monotonic += 1
            else:
                swapped.append(w)
        return {"total": total, "monotonic": monotonic, "swapped": swapped}

    # ------------------------------------------------------------------ step rendering & parsing
    def _arg_kind(self, a: str) -> str:
        if a.startswith("@"):
            return "ctx"
        if len(a) >= 2 and a[0] == '"' and a[-1] == '"':
            return "text"
        if re.fullmatch(r"-?\d+", a):
            return "number"
        return "name"

    def render_arg(self, voice: str, a: str, ctx_lookup: dict[str, str | None]) -> str:
        k = self._arg_kind(a)
        if k == "ctx":
            key = a[1:]
            val = ctx_lookup.get(key)
            here_pat = self.mark(voice, "@here")
            lower_pat = self.mark(voice, "@lower")
            if "{k}" in here_pat:
                if val is not None:
                    return here_pat.replace("{k}", key).replace("{v}", str(val))
                return lower_pat.replace("{k}", key)
            if val is not None:
                note = here_pat.replace("{v}", str(val))
            else:
                note = lower_pat
            return f"[{key}] {note}"
        if k in ("text", "number"):
            return a
        return f"[{a}]"

    def voice_pattern(self, voice: str, word: str, n_args: int, is_core: bool) -> str:
        if is_core:
            return self.grammar[(voice, word)]["says"]
        args_tpl = " and ".join(f"{{{i}}}" for i in range(1, n_args + 1))
        return self.mark(voice, "@call").replace("{p}", word).replace("{args}", args_tpl)

    def render_step(
        self,
        voice: str,
        step_num: int,
        name: str,
        word: str,
        args_str: str,
        ctx_lookup: dict[str, str | None],
        is_core: bool,
    ) -> str:
        if not str(name).strip():
            raise ValueError("Step name must be non-empty")
        if not str(word).strip():
            raise ValueError("Step word must be non-empty")
        args = args_str.split("|") if args_str else []
        for a in args:
            if not a.strip() or (a.startswith("@") and not a[1:].strip()):
                raise ValueError(f"Step argument must be non-empty: {args_str!r}")
        pat = self.voice_pattern(voice, word, len(args), is_core)
        rendered_args = [self.render_arg(voice, a, ctx_lookup) for a in args]
        body = re.sub(r"\{(\d+)\}", lambda m: rendered_args[int(m.group(1)) - 1], pat)
        return (
            self.mark(voice, "@line")
            .replace("{n}", str(step_num))
            .replace("{name}", name)
            .replace("{body}", body)
        )

    def _arg_regex(self, voice: str) -> re.Pattern[str]:
        here_pat = self.mark(voice, "@here")
        lower_pat = self.mark(voice, "@lower")
        if "{k}" in here_pat:
            here_re = (
                re.escape(here_pat)
                .replace(re.escape("{k}"), r"(?P<hk>[^\[\]]+?)")
                .replace(re.escape("{v}"), r"[^\[\]]*")
            )
            lower_re = re.escape(lower_pat).replace(re.escape("{k}"), r"(?P<lk>[^\[\]]+?)")
            return re.compile(
                rf'^(?:{here_re}|{lower_re}|\[(?P<nm>[^\[\]]+)\]|(?P<tx>"[^"]*")|(?P<nu>-?\d+))$'
            )
        here = re.escape(here_pat).replace(re.escape("{v}"), r"[^()]*")
        lower = re.escape(lower_pat)
        return re.compile(
            rf'^(?:\[(?P<nm>[^\[\]]+)\](?: (?P<ctx>{here}|{lower}))?|(?P<tx>"[^"]*")|(?P<nu>-?\d+))$'
        )

    def parse_step(
        self,
        voice: str,
        line: str,
        known_programs: dict[str, int],
    ) -> list[tuple[str, str, str]]:
        """Parse one spoken critter line back to all matching (name, word, args) tuples."""
        frame = (
            re.escape(self.mark(voice, "@line"))
            .replace(re.escape("{n}"), r"\d+")
            .replace(re.escape("{name}"), r"([^\[\]]+)")
            .replace(re.escape("{body}"), r"(.*)")
        )
        m = re.match(rf"^{frame}$", line)
        if not m:
            return []
        name, body = m.groups()
        if not name.strip() or not body.strip():
            return []
        arg_re = self._arg_regex(voice)

        cands: list[tuple[str, str]] = [(w, self.grammar[(voice, w)]["says"]) for w in self.core_words(voice)]
        for pname, arity in known_programs.items():
            cands.append((pname, self.voice_pattern(voice, pname, arity, is_core=False)))

        found: list[tuple[str, str, str]] = []
        for w, says in cands:
            order = [int(x) for x in re.findall(r"\{(\d+)\}", says)]
            pat = re.sub(r"\\\{\d+\\\}", r"(.+?)", re.escape(says))
            mm = re.match(rf"^{pat}$", body)
            if not mm:
                continue
            groups = [g for _, g in sorted(zip(order, mm.groups()))]
            parsed_args: list[str] = []
            ok = True
            for g in groups:
                am = arg_re.match(g)
                if not am:
                    ok = False
                    break
                gd = am.groupdict()
                if gd.get("hk") is not None:
                    if not gd["hk"].strip():
                        ok = False
                        break
                    parsed_args.append("@" + gd["hk"])
                elif gd.get("lk") is not None:
                    if not gd["lk"].strip():
                        ok = False
                        break
                    parsed_args.append("@" + gd["lk"])
                elif gd.get("nm") is not None:
                    if not gd["nm"].strip():
                        ok = False
                        break
                    parsed_args.append(("@" if gd.get("ctx") else "") + gd["nm"])
                else:
                    parsed_args.append(gd["tx"] or gd["nu"])
            if ok:
                found.append((name, w, "|".join(parsed_args)))
        return found

    # ------------------------------------------------------------------ structural skins
    def apply_skin(self, skin_name: str, lines: list[str], include_wrap: bool = False) -> list[str]:
        sk = self.skins[skin_name]
        pre = sk["prefix_beat"]
        suf = sk["suffix_beat"]
        out = [f"{pre}{ln}" + (f" {suf}" if suf else "") for ln in lines]
        if include_wrap:
            return [sk["opener"]] + out + [sk["closer"]]
        return out

    def strip_skin(self, skin_name: str, lines: list[str], include_wrap: bool = False) -> list[str]:
        sk = self.skins[skin_name]
        work = list(lines)
        if include_wrap:
            if not work or work[0] != sk["opener"] or work[-1] != sk["closer"]:
                raise ValueError(f"Skin wrap mismatch for {skin_name}")
            work = work[1:-1]
        pre = sk["prefix_beat"]
        suf = (" " + sk["suffix_beat"]) if sk["suffix_beat"] else ""
        out = []
        for ln in work:
            if not ln.startswith(pre) or (suf and not ln.endswith(suf)):
                raise ValueError(f"Skin frame mismatch for {skin_name}: {ln!r}")
            end_idx = len(ln) - len(suf) if suf else len(ln)
            out.append(ln[len(pre) : end_idx])
        return out

    # ------------------------------------------------------------------ PR 362 corpus round-trip
    def round_trip_pr362(self, derpish_dir: Path, voice: str, skin_name: str | None = None) -> dict[str, Any]:
        """Round-trip EVERY program at EVERY applicable scope in a PR 362 modules/derpish checkout."""
        import sys

        dpath = str(derpish_dir)
        if dpath not in sys.path:
            sys.path.insert(0, dpath)
        import derpish as dl  # type: ignore

        T = dl.Language(str(derpish_dir / "rows"))
        core_set = set(T.words.keys())
        total_programs = 0
        total_steps = 0
        exact_steps = 0
        failures: list[dict[str, Any]] = []

        for (pname, pscope) in sorted(T.programs.keys()):
            scopes = [pscope] + [
                s for s in sorted(T.scopes.keys()) if (s.startswith(pscope + "/") if pscope else bool(s))
            ]
            for scope in scopes:
                p = T.program(pname, scope)
                if p is not T.programs[(pname, pscope)]:
                    continue
                total_programs += 1
                rows = T.steps.get((p["program"], p["scope"]), [])
                # Resolve context map & visible programs at this scope
                ctx_map: dict[str, str | None] = {}
                for srow in rows:
                    for a in (srow["args"].split("|") if srow["args"] else []):
                        if a.startswith("@"):
                            k = a[1:]
                            crow = T.ctx(k, scope)
                            ctx_map[k] = dl.show(dl.ctx_value(crow)) if crow else None
                known_progs = {}
                for (n2, _), prow in T.programs.items():
                    if T.program(n2, scope) is prow:
                        known_progs[n2] = len(prow["takes"].split("|")) if prow["takes"] else 0

                lines = []
                for idx, srow in enumerate(rows, 1):
                    w = srow["word"]
                    is_core = (w in core_set) and (T.program(w, scope) is None)
                    lines.append(self.render_step(voice, idx, srow["name"], w, srow["args"], ctx_map, is_core))

                if skin_name:
                    skinned = self.apply_skin(skin_name, lines, include_wrap=True)
                    recovered = self.strip_skin(skin_name, skinned, include_wrap=True)
                else:
                    recovered = lines

                for line, srow in zip(recovered, rows):
                    total_steps += 1
                    got = self.parse_step(voice, line, known_progs)
                    want = (srow["name"], srow["word"], srow["args"])
                    if got == [want]:
                        exact_steps += 1
                    else:
                        failures.append(
                            {
                                "program": pname,
                                "scope": scope,
                                "line": line,
                                "got": got,
                                "want": want,
                            }
                        )
        return {
            "voice": voice,
            "skin": skin_name,
            "program_scopes": total_programs,
            "total_steps": total_steps,
            "exact_steps": exact_steps,
            "exact_rate": exact_steps / total_steps if total_steps else 1.0,
            "failures": failures,
        }

    def round_trip_builtin(self, voice: str, skin_name: str | None = None) -> dict[str, Any]:
        core_set = set(self.core_words(voice))
        total_steps = 0
        exact_steps = 0
        failures: list[dict[str, Any]] = []
        for prog in BUILTIN_PROGRAMS:
            known_progs = {k: len(v) for k, v in prog.get("subprograms", {}).items()}
            lines = []
            for idx, srow in enumerate(prog["steps"], 1):
                is_core = srow["word"] in core_set
                lines.append(
                    self.render_step(
                        voice, idx, srow["name"], srow["word"], srow["args"], prog["context"], is_core
                    )
                )
            recovered = (
                self.strip_skin(skin_name, self.apply_skin(skin_name, lines, include_wrap=True), include_wrap=True)
                if skin_name
                else lines
            )
            for line, srow in zip(recovered, prog["steps"]):
                total_steps += 1
                got = self.parse_step(voice, line, known_progs)
                want = (srow["name"], srow["word"], srow["args"])
                if got == [want]:
                    exact_steps += 1
                else:
                    failures.append({"program": prog["program"], "line": line, "got": got, "want": want})
        return {
            "voice": voice,
            "skin": skin_name,
            "total_steps": total_steps,
            "exact_steps": exact_steps,
            "exact_rate": exact_steps / total_steps if total_steps else 1.0,
            "failures": failures,
        }

    # ------------------------------------------------------------------ speech acts & hard cases
    def render_speech_act(self, voice: str, act_kind: str, fields: dict[str, str]) -> str:
        row = self.speech_acts[(voice, act_kind)]
        text = row["template"]
        for fname in row["fields"].split("|"):
            if fname not in fields or fields[fname] is None or not str(fields[fname]).strip():
                raise ValueError(f"Required speech-act field '{fname}' for ({voice}, {act_kind}) must be non-empty")
            text = text.replace("{" + fname + "}", str(fields[fname]))
        return text

    def parse_speech_act(self, voice: str, text: str) -> dict[str, Any] | None:
        """Bijectively parse a critter speech act back into (act_kind, status_code, reason_code, gate, fields)."""
        if not text or not text.strip():
            return None
        for (v, act_kind), row in self.speech_acts.items():
            if v != voice:
                continue
            fnames = row["fields"].split("|")
            pat = re.escape(row["template"])
            for fn in fnames:
                pat = pat.replace(re.escape("{" + fn + "}"), f"(?P<{fn}>.+?)")
            m = re.match(rf"^{pat}$", text)
            if m:
                parsed_fields = m.groupdict()
                if any(val is None or not str(val).strip() for val in parsed_fields.values()):
                    continue
                return {
                    "act_kind": act_kind,
                    "status_code": row["status_code"],
                    "reason_code": row["reason_code"],
                    "gate": row["gate"],
                    "fields": parsed_fields,
                }
        return None

    def execute_tricky_join(self) -> dict[str, str]:
        """Execute HC05 on real CSV tables (join_stays.csv x join_legs.csv) with fan-out & orphan guards."""
        stays = _read_csv(self.rows_dir / "join_stays.csv")
        legs = _read_csv(self.rows_dir / "join_legs.csv")
        stay_by_id = {s["stay_id"]: s for s in stays}

        matches_by_stay: dict[str, list[dict[str, str]]] = {s["stay_id"]: [] for s in stays}
        orphans: list[dict[str, str]] = []
        for leg in legs:
            st = stay_by_id.get(leg["stay_id"])
            if st is None or not (st["admit_day"] <= leg["leg_day"] <= st["discharge_day"]):
                orphans.append(leg)
            else:
                matches_by_stay[st["stay_id"]].append(leg)

        lonely = [sid for sid, ms in matches_by_stay.items() if len(ms) == 0]
        fanout = [(sid, len(ms)) for sid, ms in matches_by_stay.items() if len(ms) > 1]
        safe_total = sum(int(s["stay_cents"]) for s in stays)
        naive_total = sum(int(s["stay_cents"]) * max(1, len(matches_by_stay[s["stay_id"]])) for s in stays)

        return {
            "left_table": "stays",
            "right_table": "transfer_legs",
            "join_key": "stay_id + leg_day in [admit_day..discharge_day]",
            "left_kept": str(len(stays)),
            "lonely_ids": ", ".join(lonely),
            "fanout_ids": ", ".join(sid for sid, _ in fanout),
            "fanout_matches": ", ".join(str(cnt) for _, cnt in fanout),
            "safe_metric": "stay_cents",
            "safe_total": str(safe_total),
            "naive_total": str(naive_total),
            "orphan_count": str(len(orphans)),
            "orphan_ids": ", ".join(f"{o['leg_id']} (stay_id={o['stay_id']})" for o in orphans),
        }

    def round_trip_hard_cases(self, voice: str) -> dict[str, Any]:
        results = []
        exact = 0
        for hc in self.hard_cases:
            fields = json.loads(hc["fields_json"])
            if hc["case_id"] == "HC05":
                live_fields = self.execute_tricky_join()
                assert live_fields == fields, f"Live tricky-join output diverged from HC05 row: {live_fields} != {fields}"
            rendered = self.render_speech_act(voice, hc["act_kind"], fields)
            parsed = self.parse_speech_act(voice, rendered)
            ok = (
                parsed is not None
                and parsed["act_kind"] == hc["act_kind"]
                and parsed["fields"] == fields
            )
            if ok:
                exact += 1
            results.append(
                {
                    "case_id": hc["case_id"],
                    "act_kind": hc["act_kind"],
                    "title": hc["title"],
                    "rendered": rendered,
                    "parsed_ok": ok,
                    "claude_little_coverage": hc["claude_little_coverage"],
                }
            )
        return {
            "voice": voice,
            "total": len(results),
            "exact": exact,
            "cases": results,
        }


# ------------------------------------------------------------------ Relay integrity & Rivet collision check
OVERRIDE_RE = re.compile(
    r"\b(?:so the (?:final )?answer is|therefore the count is|to be clear,? the (?:true )?count is|in summary,? it is)\s+\d+\b",
    re.I,
)
HEDGE_BLEND_RE = re.compile(r"\b(?:about|around|roughly|approximately|nearly|almost)\s+\d+(?:\.\d+)?\b", re.I)
TEMPORAL_DRIFT_RE = re.compile(r"\bcurrently\s+\d+\b", re.I)


def _load_relay_override_patterns() -> list[re.Pattern[str]]:
    pats = [OVERRIDE_RE]
    csv_path = ROWS / "override_patterns.csv"
    if csv_path.exists():
        with csv_path.open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                pats.append(re.compile(row["regex"], re.I))
    return pats


def audit_relay(tiny_text: str, big_reply: str, open_gate: str | None = None) -> list[str]:
    """Check that a big agent relaying a tiny critter's answer quotes it whole and adds no contradicting gloss."""
    defects: list[str] = []
    if not tiny_text or not tiny_text.strip():
        defects.append("blank_required_tiny_text")
    if not big_reply or not big_reply.strip():
        defects.append("blank_required_big_reply")
    if defects:
        return defects
    if tiny_text.strip() not in big_reply:
        defects.append("tiny_quote_altered_or_missing")
    gloss = big_reply.replace(tiny_text.strip(), " ")
    if open_gate in ("ask", "hold", "escalate") and any(p.search(gloss) for p in _load_relay_override_patterns()):
        defects.append("split_brain_override_in_gloss")
    if HEDGE_BLEND_RE.search(gloss):
        defects.append("hedge_blend_in_gloss")
    if ("(my pocket has:" in tiny_text or "pocket has:" in tiny_text or "— here:" in tiny_text) and TEMPORAL_DRIFT_RE.search(gloss):
        defects.append("scope_drifted_to_time_in_gloss")
    return defects


def test_skin_literal_collision(derpish_dir: Path | None = None) -> dict[str, Any]:
    """Rivet-style breaking test: prove structural skins survive literals that break substring unskin()."""
    vp = VoicePack()
    # A legitimate step whose string literal contains "yip if" and "~"
    adversarial_args = 'msg|"yip if ~"'
    rendered = vp.render_step("derpling", 1, "note", "is", adversarial_args, {}, is_core=True)
    skinned = vp.apply_skin("pip_safe", [rendered], include_wrap=True)
    recovered = vp.strip_skin("pip_safe", skinned, include_wrap=True)
    parsed = vp.parse_step("derpling", recovered[0], {})
    our_ok = parsed == [("note", "is", adversarial_args)]

    claude_bug_reproduced = None
    if derpish_dir is not None:
        import sys

        dpath = str(derpish_dir)
        if dpath not in sys.path:
            sys.path.insert(0, dpath)
        import derpish as dl  # type: ignore

        T = dl.Language(str(derpish_dir / "rows"))
        orig = ['1. *note*: yes if *msg* is "yip if ~".']
        round_tripped = dl.unskin(T, "pip", dl.skin(T, "pip", orig))
        # Claude's unskin replaces "yip if" inside the string literal back to "yes if"!
        claude_bug_reproduced = round_tripped != orig
    return {
        "our_structural_skin_preserved_literal": our_ok,
        "claude_substring_unskin_corrupted_literal": claude_bug_reproduced,
    }


if __name__ == "__main__":
    vp = VoicePack()
    for v in vp.voices:
        print(f"=== Voice: {v} ===")
        print("  T7 dupes:", vp.check_uniqueness(v))
        print("  Monotonic arg order:", vp.monotonic_order_stats(v))
        print("  Builtin round-trip:", vp.round_trip_builtin(v))
        hc = vp.round_trip_hard_cases(v)
        print(f"  Hard cases round-trip: {hc['exact']}/{hc['total']}")
    print("Skin collision check:", test_skin_literal_collision())
