# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Row-driven human next-ask tree predictor, U9 negative-space detector, and held-out backtest for Terrain.

Extends modules/terrain with:
  1. Owner move grammar (rows/move_grammar.csv, state_signals.csv, persona_lenses.csv, anti_cliche.csv)
     linked directly to legacy moves.csv, personas.csv, contexts.csv, and journeys.csv.
  2. Multi-step (depth 1..3) probability-calibrated tree expansion (sibling p <= 1.0, T5-clean)
     with concrete non-hedging expect forecasts.
  3. U9 Unconventional Fork — Negative-Space / Blind-Spot Detector across recent turn history
     OR walked branches of an existing nodes.csv tree.
  4. Transparent 3-way Held-Out Historical Backtest (Incumbent vs Phase-A Blind Build vs Challenger)
     on N=17 chronological WILL-DIRECT episodes (rows/heldout_will_asks.csv -> rows/backtest_results.csv).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import importlib.util
import json
import math
import os
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable

import terrain

MOVE_FAMILIES: tuple[str, ...] = (
    "concretize_ugly_data",
    "raise_floor_invert",
    "adversarial_break",
    "cross_pollinate",
    "collapse_human_friction",
    "close_feedback_loop",
)

# Charitable mapping from origin/master moves.csv (13 moves) onto the 6 human move families.
LEGACY_MOVE_TO_FAMILY: dict[str, str] = {
    "stretch": "concretize_ugly_data",
    "isolate": "concretize_ugly_data",
    "add": "raise_floor_invert",
    "leap": "raise_floor_invert",
    "correct": "adversarial_break",
    "cross": "cross_pollinate",
    "reuse": "cross_pollinate",
    "vague": "collapse_human_friction",
    "lost": "collapse_human_friction",
    "why": "collapse_human_friction",
    "soften": "collapse_human_friction",
    "undo": "collapse_human_friction",
    "compare": "close_feedback_loop",
}

SKIP_TOKENS: frozenset[str] = frozenset({
    "a", "added", "agent", "agents", "all", "alongside", "already", "also",
    "an", "and", "any", "are", "as", "ask", "at", "be", "been", "before",
    "between", "both", "branch", "built", "by", "can", "claude", "codex",
    "commit", "complete", "completed", "created", "dec", "did", "do", "does",
    "done", "draft", "drafted", "each", "finished", "first", "fixed", "for",
    "from", "gemini", "had", "has", "have", "how", "if", "implemented", "in",
    "into", "is", "it", "its", "just", "landed", "made", "make", "merged",
    "more", "new", "not", "now", "of", "on", "one", "only", "or", "other",
    "our", "out", "over", "pr", "pushed", "ready", "run", "shipped", "so",
    "some", "team", "than", "that", "the", "their", "them", "then", "there",
    "these", "this", "to", "today", "two", "up", "updated", "use", "used",
    "using", "was", "we", "were", "what", "when", "where", "which", "while",
    "who", "will", "with", "without", "work", "working", "works", "would",
    "wrote",
})


@dataclass(frozen=True)
class GrammarMove:
    move_id: str
    move_family: str
    legacy_move: str
    default_persona: str
    short_label: str
    base_prior: float
    equilibrium_share: float
    default_lens: str
    ask_template: str
    expect_template: str
    rationale_why: str
    next_moves: tuple[str, ...]
    signature_terms: tuple[str, ...]


@dataclass(frozen=True)
class StateSignal:
    signal_id: str
    keywords: tuple[str, ...]
    boost_family: str
    boost_moves: tuple[str, ...]
    weight: float
    why: str


@dataclass(frozen=True)
class PersonaLens:
    lens_id: str
    lens_name: str
    mapped_persona: str
    primary_family: str
    secondary_family: str
    trigger_cues: tuple[str, ...]
    weight: float
    voice_question: str


@dataclass(frozen=True)
class AntiClicheRule:
    cliche_id: str
    patterns: tuple[str, ...]
    penalty: float
    replacement_family: str
    why_cliche: str


@dataclass
class GrammarCatalog:
    moves: dict[str, GrammarMove]
    signals: list[StateSignal]
    lenses: dict[str, PersonaLens]
    cliches: list[AntiClicheRule]
    contexts: list[dict[str, str]]
    journeys: list[dict[str, str]]


@dataclass
class BlindSpotGap:
    move_family: str
    recent_share: float
    equilibrium_share: float
    turns_since_seen: int
    deficit_score: float
    boost_applied: float


@dataclass
class NegativeSpaceSummary:
    enabled: bool
    source: str
    history_turns: int
    dominant_rut_family: str | None
    rut_share: float
    blind_spots: list[BlindSpotGap] = field(default_factory=list)


@dataclass
class PredictedNode:
    node_id: str
    depth: int
    move_id: str
    move_family: str
    legacy_move: str
    persona: str
    persona_lens: str
    short_label: str
    ask: str
    expect: str
    why: str
    p: float
    path_p: float
    raw_score: float
    matched_signals: list[str] = field(default_factory=list)
    negative_space_boost: float = 0.0
    cliche_penalty: float = 0.0
    children: list["PredictedNode"] = field(default_factory=list)


@dataclass
class PredictionTree:
    state_text: str
    subject: str
    crossing_hint: str
    max_depth: int
    family_probs: dict[str, float]
    family_entropy_norm: float
    top5_distinct_families: int
    active_lenses: list[str]
    negative_space: NegativeSpaceSummary
    children: list[PredictedNode]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _pipe_items(raw: str) -> tuple[str, ...]:
    return tuple(piece.strip().lower() for piece in raw.split("|") if piece.strip())


def _words(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", text)


def _clean_lower(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def _cue_matches(norm_text: str, word_set: set[str], cue: str) -> bool:
    if not cue:
        return False
    if " " in cue or "-" in cue:
        return cue in norm_text
    if cue in word_set:
        return True
    if len(cue) >= 5:
        for w in word_set:
            if len(w) >= 5 and (w.startswith(cue) or cue.startswith(w)):
                return True
    return False


def load_catalog() -> GrammarCatalog:
    known_legacy_moves = {r["move"] for r in terrain.rd("moves")}
    known_personas = {r["persona"] for r in terrain.rd("personas")}

    moves: dict[str, GrammarMove] = {}
    for r in terrain.rd("move_grammar"):
        fam = r["move_family"].strip()
        leg = r["legacy_move"].strip()
        per = r["default_persona"].strip()
        if fam not in MOVE_FAMILIES:
            raise ValueError(f"Unknown move_family {fam!r} on {r['move_id']}")
        if leg not in known_legacy_moves:
            raise ValueError(f"Unknown legacy_move {leg!r} on {r['move_id']}")
        if per not in known_personas:
            raise ValueError(f"Unknown default_persona {per!r} on {r['move_id']}")
        gm = GrammarMove(
            move_id=r["move_id"].strip(),
            move_family=fam,
            legacy_move=leg,
            default_persona=per,
            short_label=r["short_label"].strip(),
            base_prior=float(r["base_prior"]),
            equilibrium_share=float(r["equilibrium_share"]),
            default_lens=r["default_lens"].strip(),
            ask_template=r["ask_template"].strip(),
            expect_template=r["expect_template"].strip(),
            rationale_why=r["rationale_why"].strip(),
            next_moves=tuple(x.strip() for x in r["next_moves"].split("|") if x.strip()),
            signature_terms=_pipe_items(r["signature_terms"]),
        )
        moves[gm.move_id] = gm

    for gm in moves.values():
        for nxt in gm.next_moves:
            if nxt not in moves:
                raise ValueError(f"{gm.move_id} references unknown next_move {nxt!r}")

    lenses: dict[str, PersonaLens] = {}
    for r in terrain.rd("persona_lenses"):
        mp = r["mapped_persona"].strip()
        if mp not in known_personas:
            raise ValueError(f"Lens {r['lens_id']} references unknown persona {mp!r}")
        pl = PersonaLens(
            lens_id=r["lens_id"].strip(),
            lens_name=r["lens_name"].strip(),
            mapped_persona=mp,
            primary_family=r["primary_family"].strip(),
            secondary_family=r["secondary_family"].strip(),
            trigger_cues=_pipe_items(r["trigger_cues"]),
            weight=float(r["weight"]),
            voice_question=r["voice_question"].strip(),
        )
        lenses[pl.lens_id] = pl

    for gm in moves.values():
        if gm.default_lens not in lenses:
            raise ValueError(f"{gm.move_id} references unknown lens {gm.default_lens!r}")

    signals: list[StateSignal] = []
    for r in terrain.rd("state_signals"):
        fam = r["boost_family"].strip()
        if fam not in MOVE_FAMILIES:
            raise ValueError(f"Signal {r['signal_id']} unknown family {fam!r}")
        bm = tuple(x.strip() for x in r["boost_moves"].split("|") if x.strip())
        for mid in bm:
            if mid not in moves:
                raise ValueError(f"Signal {r['signal_id']} unknown move {mid!r}")
        signals.append(
            StateSignal(
                signal_id=r["signal_id"].strip(),
                keywords=_pipe_items(r["keywords"]),
                boost_family=fam,
                boost_moves=bm,
                weight=float(r["weight"]),
                why=r["why"].strip(),
            )
        )

    cliches: list[AntiClicheRule] = []
    for r in terrain.rd("anti_cliche"):
        cliches.append(
            AntiClicheRule(
                cliche_id=r["cliche_id"].strip(),
                patterns=_pipe_items(r["pattern"]),
                penalty=float(r["penalty"]),
                replacement_family=r["replacement_family"].strip(),
                why_cliche=r["why_cliche"].strip(),
            )
        )

    return GrammarCatalog(
        moves=moves,
        signals=signals,
        lenses=lenses,
        cliches=cliches,
        contexts=terrain.rd("contexts"),
        journeys=terrain.rd("journeys"),
    )


def infer_subject_and_crossing(state_text: str, catalog: GrammarCatalog) -> tuple[str, str]:
    compact = re.sub(r"\s+", " ", state_text).strip()
    if not compact:
        return "this work", "dashboard x row apps"

    file_ref = re.search(r"\b([a-zA-Z0-9_-]+\.(?:py|csv|md|html|xlsx|pdf|zip))\b", compact)
    rule_ref = re.search(r"\b((?:rule\s+)?(?:P\d{1,2}|U\d{1,2}|D\d|PR\s*\d+))\b", compact)

    salient: list[str] = []
    seen: set[str] = set()
    for tok in _words(compact):
        low = tok.lower()
        if low in SKIP_TOKENS or low.isdigit() or len(low) < 2:
            continue
        if low not in seen:
            seen.add(low)
            salient.append(tok)

    if file_ref and salient:
        anchor = file_ref.group(1)
        more = [t for t in salient[:4] if t.lower() not in anchor.lower()]
        subject = f"{anchor} ({' '.join(more[:2])})" if more else anchor
    elif rule_ref and salient:
        anchor = rule_ref.group(1).strip()
        more = [t for t in salient[:4] if t.lower() not in anchor.lower()]
        subject = f"{anchor} ({' '.join(more[:2])})" if more else anchor
    elif salient:
        subject = " ".join(salient[:4])
    else:
        subject = "this artifact"

    # Match contexts.csv worlds to propose a grounded cross-world pairing
    norm = _clean_lower(state_text)
    tok_set = {w.lower() for w in _words(norm)}
    ctx_hits: list[tuple[int, str]] = []
    for ctx in catalog.contexts:
        cname = ctx["context"].strip()
        cwords = _words((cname + " " + ctx.get("what it brings", "")).lower())
        hits = sum(1 for cw in cwords if len(cw) >= 4 and _cue_matches(norm, tok_set, cw))
        ctx_hits.append((hits, cname))
    ctx_hits.sort(key=lambda x: (-x[0], x[1]))
    if len(ctx_hits) >= 2 and ctx_hits[0][0] > 0:
        c1 = ctx_hits[0][1]
        c2 = ctx_hits[1][1] if ctx_hits[1][0] > 0 else ("newspaper" if c1 != "newspaper" else "row apps")
        crossing = f"{c1} x {c2}"
    else:
        crossing = "dashboard x row apps"

    return subject, crossing


def evaluate_anti_cliche(text: str, catalog: GrammarCatalog) -> tuple[float, list[str]]:
    norm = _clean_lower(text)
    tok_set = {w.lower() for w in _words(norm)}
    total = 0.0
    hits: list[str] = []
    for rule in catalog.cliches:
        if any(_cue_matches(norm, tok_set, pat) for pat in rule.patterns):
            total += rule.penalty
            hits.append(rule.cliche_id)
    return total, hits


def _softmax_dist(scores: dict[str, float], temperature: float = 1.30) -> dict[str, float]:
    if not scores:
        return {}
    peak = max(scores.values())
    exps = {k: math.exp((v - peak) / max(temperature, 1e-4)) for k, v in scores.items()}
    denom = sum(exps.values()) or 1.0
    return {k: exps[k] / denom for k in scores}


def _entropy_normalized(probs: dict[str, float]) -> float:
    n = len(probs)
    if n <= 1:
        return 0.0
    val = -sum(p * math.log(p) for p in probs.values() if p > 1e-12)
    return round(val / math.log(n), 4)


def classify_history_turn(turn_text: str, catalog: GrammarCatalog) -> dict[str, float]:
    norm = _clean_lower(turn_text)
    tok_set = {w.lower() for w in _words(norm)}
    scores = {fam: 0.10 for fam in MOVE_FAMILIES}
    for gm in catalog.moves.values():
        hits = sum(1 for cue in gm.signature_terms if _cue_matches(norm, tok_set, cue))
        if hits:
            scores[gm.move_family] += 0.45 * min(hits, 3)
    for sig in catalog.signals:
        hits = sum(1 for kw in sig.keywords if _cue_matches(norm, tok_set, kw))
        if hits:
            scores[sig.boost_family] += 0.14 * min(hits, 2)
    return _softmax_dist(scores, temperature=0.85)


def tree_walk_history(tree_name: str) -> list[str]:
    """Extract chronological walked branch asks + move families from rows/nodes.csv & walks.csv."""
    nodes_by_id = {r["id"]: r for r in terrain.rd("nodes")}
    out: list[str] = []
    for w in terrain.rd("walks"):
        node = nodes_by_id.get(w["node"])
        if node and (not tree_name or node["tree"] == tree_name):
            fam = LEGACY_MOVE_TO_FAMILY.get(node["move"], "")
            out.append(f"{node['move']} {fam} {node['ask']}")
    return out


def compute_negative_space(
    recent_history: Iterable[str] | None,
    catalog: GrammarCatalog,
    tree_name: str | None = None,
    window_k: int = 5,
    enabled: bool = True,
    neg_weight: float = 0.72,
) -> tuple[NegativeSpaceSummary, dict[str, float]]:
    source = f"tree:{tree_name}" if tree_name else "history"
    raw_turns = list(recent_history or [])
    if tree_name:
        raw_turns = tree_walk_history(tree_name) + raw_turns
    turns = [t.strip() for t in raw_turns if t and t.strip()]

    if not enabled or not turns:
        return (
            NegativeSpaceSummary(
                enabled=enabled,
                source=source,
                history_turns=len(turns),
                dominant_rut_family=None,
                rut_share=0.0,
                blind_spots=[],
            ),
            {fam: 0.0 for fam in MOVE_FAMILIES},
        )

    window = turns[-window_k:]
    n = len(window)
    gamma = 0.85

    eq_map: dict[str, float] = {}
    for fam in MOVE_FAMILIES:
        vals = [gm.equilibrium_share for gm in catalog.moves.values() if gm.move_family == fam]
        eq_map[fam] = sum(vals) / max(len(vals), 1)
    eq_tot = sum(eq_map.values()) or 1.0
    eq_map = {fam: val / eq_tot for fam, val in eq_map.items()}

    dists = [classify_history_turn(t, catalog) for t in window]
    weighted = {fam: 0.0 for fam in MOVE_FAMILIES}
    w_sum = 0.0
    for idx, dist in enumerate(dists):
        w = gamma ** (n - 1 - idx)
        w_sum += w
        for fam in MOVE_FAMILIES:
            weighted[fam] += w * dist[fam]
    shares = {fam: weighted[fam] / max(w_sum, 1e-9) for fam in MOVE_FAMILIES}

    streaks: dict[str, int] = {}
    for fam in MOVE_FAMILIES:
        cnt = 0
        for dist in reversed(dists):
            if dist[fam] < 0.22:
                cnt += 1
            else:
                break
        streaks[fam] = cnt

    dom_fam = max(MOVE_FAMILIES, key=lambda f: shares[f])
    dom_share = shares[dom_fam]
    rut_fam = dom_fam if (n >= 2 and dom_share >= 0.34) else None

    scale = min(1.0, n / 3.0)
    boosts: dict[str, float] = {}
    gaps: list[BlindSpotGap] = []
    for fam in MOVE_FAMILIES:
        eq = eq_map[fam]
        sh = shares[fam]
        raw_def = max(0.0, 1.0 - (sh / max(eq, 1e-6)))
        deficit = round(raw_def * (1.0 + 0.16 * streaks[fam]) * scale, 4)
        adj = neg_weight * deficit
        if sh > eq * 1.50 and n >= 2:
            adj -= 0.70 * (sh - eq * 1.50) * scale
        boosts[fam] = round(adj, 4)
        gaps.append(
            BlindSpotGap(
                move_family=fam,
                recent_share=round(sh, 4),
                equilibrium_share=round(eq, 4),
                turns_since_seen=streaks[fam],
                deficit_score=deficit,
                boost_applied=round(adj, 4),
            )
        )

    gaps.sort(key=lambda g: (-g.deficit_score, -g.turns_since_seen, g.move_family))
    return (
        NegativeSpaceSummary(
            enabled=True,
            source=source,
            history_turns=n,
            dominant_rut_family=rut_fam,
            rut_share=round(dom_share, 4),
            blind_spots=gaps,
        ),
        boosts,
    )


def _diverse_pick(
    cand_scores: dict[str, float],
    catalog: GrammarCatalog,
    limit: int,
    repeat_penalty: float,
) -> list[tuple[str, float]]:
    pool = dict(cand_scores)
    chosen: list[tuple[str, float]] = []
    seen_fam = {fam: 0 for fam in MOVE_FAMILIES}
    while pool and len(chosen) < limit:
        best = max(pool, key=lambda mid: pool[mid] - repeat_penalty * seen_fam[catalog.moves[mid].move_family])
        eff = pool[best] - repeat_penalty * seen_fam[catalog.moves[best].move_family]
        chosen.append((best, eff))
        seen_fam[catalog.moves[best].move_family] += 1
        del pool[best]
    return chosen


def expand_terrain(
    state_text: str,
    recent_history: Iterable[str] | None = None,
    tree_name: str | None = None,
    catalog: GrammarCatalog | None = None,
    max_depth: int = 3,
    branch_factors: tuple[int, int, int] = (6, 3, 2),
    use_negative_space: bool = True,
    temperature: float = 1.25,
) -> PredictionTree:
    if catalog is None:
        catalog = load_catalog()
    max_depth = max(1, min(max_depth, 3))

    subject, crossing_hint = infer_subject_and_crossing(state_text, catalog)
    neg_summary, neg_boosts = compute_negative_space(
        recent_history=recent_history,
        catalog=catalog,
        tree_name=tree_name,
        enabled=use_negative_space,
    )

    norm = _clean_lower(state_text)
    tok_set = {w.lower() for w in _words(norm)}

    scores: dict[str, float] = {
        mid: math.log(max(gm.base_prior, 1e-4)) for mid, gm in catalog.moves.items()
    }
    sig_hits_by_move: dict[str, list[str]] = {mid: [] for mid in catalog.moves}

    fam_hits = {fam: 0 for fam in MOVE_FAMILIES}
    for sig in catalog.signals:
        matched_kw = sum(1 for kw in sig.keywords if _cue_matches(norm, tok_set, kw))
        if not matched_kw:
            continue
        fam_hits[sig.boost_family] += 1
        damp = 1.0 / (1.0 + 0.22 * (fam_hits[sig.boost_family] - 1))
        gain = sig.weight * (1.0 + 0.14 * min(matched_kw - 1, 2)) * damp
        for gm in catalog.moves.values():
            if gm.move_id in sig.boost_moves:
                scores[gm.move_id] += gain
                sig_hits_by_move[gm.move_id].append(sig.signal_id)
            elif gm.move_family == sig.boost_family:
                scores[gm.move_id] += 0.35 * gain

    lens_ranked: list[tuple[str, float]] = []
    for lens in catalog.lenses.values():
        cues = sum(1 for c in lens.trigger_cues if _cue_matches(norm, tok_set, c))
        if cues:
            lw = lens.weight * (1.0 + 0.12 * min(cues - 1, 3))
            lens_ranked.append((lens.lens_id, lw))
            for gm in catalog.moves.values():
                if gm.move_family == lens.primary_family:
                    scores[gm.move_id] += lw
                elif gm.move_family == lens.secondary_family:
                    scores[gm.move_id] += 0.40 * lw
                if gm.default_lens == lens.lens_id:
                    scores[gm.move_id] += 0.20 * lw

    lens_ranked.sort(key=lambda item: -item[1])
    active_lenses = [lid for lid, _ in lens_ranked[:3]] or ["empirical_skeptic", "craft_bar_raiser"]

    for gm in catalog.moves.values():
        res_hits = sum(1 for cue in gm.signature_terms if _cue_matches(norm, tok_set, cue))
        if res_hits:
            scores[gm.move_id] += 0.15 * min(res_hits, 3)
        scores[gm.move_id] += neg_boosts.get(gm.move_family, 0.0)

    rendered_ask: dict[str, str] = {}
    rendered_expect: dict[str, str] = {}
    cliche_pen: dict[str, float] = {}
    for mid, gm in catalog.moves.items():
        ask_txt = gm.ask_template.format(subject=subject, crossing_hint=crossing_hint)
        exp_txt = gm.expect_template.format(subject=subject, crossing_hint=crossing_hint)
        pen_a, _ = evaluate_anti_cliche(ask_txt, catalog)
        pen_e, _ = evaluate_anti_cliche(exp_txt, catalog)
        pen = pen_a + pen_e
        rendered_ask[mid] = ask_txt
        rendered_expect[mid] = exp_txt
        cliche_pen[mid] = pen
        scores[mid] -= pen

    move_post = _softmax_dist(scores, temperature=temperature * 1.05)
    fam_probs = {fam: 0.0 for fam in MOVE_FAMILIES}
    for mid, p_val in move_post.items():
        fam_probs[catalog.moves[mid].move_family] += p_val
    f_sum = sum(fam_probs.values()) or 1.0
    fam_probs = {fam: round(fam_probs[fam] / f_sum, 4) for fam in MOVE_FAMILIES}

    def _normalize_exact_one(raw_probs: dict[str, float], ordered_ids: list[str]) -> dict[str, float]:
        """Round probabilities cleanly while guaranteeing sum(p) <= 1.0000 (T5 invariant)."""
        rounded = {mid: round(raw_probs[mid], 4) for mid in ordered_ids}
        diff = round(1.0 - sum(rounded.values()), 4)
        if ordered_ids and abs(diff) <= 0.01:
            lead = ordered_ids[0]
            rounded[lead] = round(max(0.0001, rounded[lead] + diff), 4)
        return rounded

    def _grow(
        parent_mid: str | None,
        used: set[str],
        depth: int,
        parent_path_p: float,
        prefix: str,
    ) -> list[PredictedNode]:
        if depth > max_depth:
            return []
        width = branch_factors[min(depth - 1, len(branch_factors) - 1)]
        local_scores: dict[str, float] = {}
        for mid, gm in catalog.moves.items():
            if mid in used:
                continue
            sc = scores[mid]
            if parent_mid is not None:
                parent_gm = catalog.moves[parent_mid]
                if mid in parent_gm.next_moves:
                    rank_idx = parent_gm.next_moves.index(mid)
                    sc += 1.25 - 0.18 * rank_idx
                elif gm.move_family != parent_gm.move_family:
                    sc += 0.15
                else:
                    sc -= 0.35
            local_scores[mid] = sc

        chosen = _diverse_pick(
            local_scores,
            catalog=catalog,
            limit=width,
            repeat_penalty=0.70 if depth == 1 else 0.55,
        )
        ordered_ids = [mid for mid, _ in chosen]
        raw_p = _softmax_dist(dict(chosen), temperature=temperature)
        norm_p = _normalize_exact_one(raw_p, ordered_ids)

        out_nodes: list[PredictedNode] = []
        for idx, (mid, eff_sc) in enumerate(chosen, start=1):
            gm = catalog.moves[mid]
            nid = f"{prefix}.{idx}" if prefix else f"p.{idx}"
            p_here = norm_p[mid]
            path_here = round(parent_path_p * p_here, 4)
            node = PredictedNode(
                node_id=nid,
                depth=depth,
                move_id=mid,
                move_family=gm.move_family,
                legacy_move=gm.legacy_move,
                persona=gm.default_persona,
                persona_lens=gm.default_lens,
                short_label=gm.short_label,
                ask=rendered_ask[mid],
                expect=rendered_expect[mid],
                why=gm.rationale_why,
                p=p_here,
                path_p=path_here,
                raw_score=round(eff_sc, 4),
                matched_signals=list(sig_hits_by_move[mid]),
                negative_space_boost=neg_boosts.get(gm.move_family, 0.0),
                cliche_penalty=round(cliche_pen[mid], 4),
                children=[],
            )
            node.children = _grow(
                parent_mid=mid,
                used=used | {mid},
                depth=depth + 1,
                parent_path_p=parent_path_p * p_here,
                prefix=nid,
            )
            out_nodes.append(node)
        return out_nodes

    top_nodes = _grow(parent_mid=None, used=set(), depth=1, parent_path_p=1.0, prefix="")
    distinct5 = len({n.move_family for n in top_nodes[:5]})
    return PredictionTree(
        state_text=state_text,
        subject=subject,
        crossing_hint=crossing_hint,
        max_depth=max_depth,
        family_probs=fam_probs,
        family_entropy_norm=_entropy_normalized(fam_probs),
        top5_distinct_families=distinct5,
        active_lenses=active_lenses,
        negative_space=neg_summary,
        children=top_nodes,
    )


def draw_prediction_html(tree: PredictionTree) -> str:
    """Self-contained interactive explorer (dup-scan & core-line clean; gamer check: Into the Breach, Slay the Spire, Civ VI)."""
    json_safe = json.dumps(tree.to_dict(), ensure_ascii=False).translate({60: "\\u003c"})
    subj_esc = html.escape(tree.subject)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Terrain Next-Ask Predictor — {subj_esc}</title>
<style>
  :root {{
    --bg-canvas: #0f141c;
    --bg-card: #171f2c;
    --bg-pill: #1f2a3c;
    --ink-main: #eef3fb;
    --ink-dim: #9fb0c7;
    --border-line: #32445f;
    --focus-line: #56c2ff;
    --spot-warn: #ffb454;
    --prob-good: #6be695;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 20px;
    font: 14px/1.45 system-ui, -apple-system, Segoe UI, sans-serif;
    background: var(--bg-canvas); color: var(--ink-main);
  }}
  header {{
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    gap: 12px; padding: 14px 18px; background: var(--bg-card);
    border: 1px solid var(--border-line); border-radius: 10px; margin-bottom: 14px;
  }}
  h1 {{ font-size: 1.12rem; margin: 0; }}
  .meta {{ color: var(--ink-dim); font-size: 0.85rem; margin-top: 4px; }}
  .toolbar {{ display: flex; gap: 8px; flex-wrap: wrap; }}
  button {{
    background: var(--bg-pill); color: var(--ink-main);
    border: 1px solid var(--border-line); border-radius: 6px;
    padding: 6px 11px; cursor: pointer; font-size: 0.82rem;
  }}
  button:hover, button:focus-visible {{ border-color: var(--focus-line); outline: none; }}
  .hud {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
    gap: 12px; margin-bottom: 16px;
  }}
  .panel {{
    background: var(--bg-card); border: 1px solid var(--border-line);
    border-radius: 10px; padding: 12px 14px;
  }}
  .panel h2 {{ font-size: 0.88rem; margin: 0 0 8px 0; color: var(--focus-line); }}
  .meter {{ display: flex; align-items: center; gap: 8px; margin: 5px 0; font-size: 0.81rem; }}
  .meter-name {{ width: 165px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
  .meter-rail {{ flex: 1; height: 8px; background: #0a0e14; border-radius: 4px; overflow: hidden; }}
  .meter-bar {{ height: 100%; background: var(--focus-line); }}
  .meter-bar.warn {{ background: var(--spot-warn); }}
  .branch-list {{ display: flex; flex-direction: column; gap: 10px; }}
  .branch {{
    background: var(--bg-card); border: 1px solid var(--border-line);
    border-left: 4px solid var(--focus-line); border-radius: 8px;
    padding: 10px 14px; cursor: pointer;
    transition: transform 120ms ease, border-color 120ms ease;
  }}
  .branch:hover, .branch:focus-visible {{ border-color: var(--prob-good); transform: translateX(2px); outline: none; }}
  @media (prefers-reduced-motion: reduce) {{
    .branch {{ transition: none; }}
    .branch:hover {{ transform: none; }}
  }}
  .branch-top {{ display: flex; justify-content: space-between; gap: 8px; flex-wrap: wrap; align-items: baseline; }}
  .tag {{
    font-size: 0.73rem; padding: 2px 7px; border-radius: 999px;
    background: var(--bg-pill); border: 1px solid var(--border-line); color: var(--ink-dim);
  }}
  .tag.prob {{ color: var(--prob-good); border-color: #2c6e49; font-weight: 600; }}
  .tag.spot {{ color: var(--spot-warn); border-color: #7a5320; }}
  .ask-line {{ margin: 7px 0 4px 0; font-size: 0.94rem; }}
  .expect-line {{ margin: 0 0 3px 0; color: #c4d7f2; font-size: 0.82rem; }}
  .why-line {{ margin: 0; color: var(--ink-dim); font-size: 0.80rem; }}
  .kids {{
    margin-top: 10px; margin-left: 14px; padding-left: 14px;
    border-left: 2px dashed var(--border-line);
    display: flex; flex-direction: column; gap: 8px;
  }}
  .collapsed {{ display: none !important; }}
</style>
</head>
<body>
<header>
  <div>
    <h1>Terrain Next-Ask Tree — <span id="hdr-subj"></span></h1>
    <div class="meta" id="hdr-meta"></div>
  </div>
  <div class="toolbar">
    <button id="act-open-all" type="button">Expand 3 Levels</button>
    <button id="act-top-only" type="button">Level 1 Only</button>
  </div>
</header>
<section class="hud">
  <div class="panel">
    <h2>Calibrated 6-Family Posterior</h2>
    <div id="posterior-list"></div>
  </div>
  <div class="panel">
    <h2>U9 Negative-Space / Blind-Spot Radar</h2>
    <div id="radar-list"></div>
  </div>
</section>
<main class="branch-list" id="tree-host" role="tree" aria-label="Predicted human next asks"></main>
<script type="application/json" id="terrain-payload">{json_safe}</script>
<script>
const MODEL = JSON.parse(document.getElementById("terrain-payload").textContent);
document.getElementById("hdr-subj").textContent = MODEL.subject;
document.getElementById("hdr-meta").textContent =
  `Prior state: "${{MODEL.state_text}}" · Crossing: ${{MODEL.crossing_hint}} · Entropy: ${{MODEL.family_entropy_norm}} · Top-5 families: ${{MODEL.top5_distinct_families}}/5`;

const postHost = document.getElementById("posterior-list");
Object.entries(MODEL.family_probs).sort((a, b) => b[1] - a[1]).forEach(([fam, prob]) => {{
  const pct = Math.round(prob * 100);
  const row = document.createElement("div");
  row.className = "meter";
  const lbl = document.createElement("span");
  lbl.className = "meter-name";
  lbl.textContent = fam;
  const rail = document.createElement("div");
  rail.className = "meter-rail";
  const fill = document.createElement("div");
  fill.className = "meter-bar";
  fill.style.width = pct + "%";
  rail.appendChild(fill);
  const num = document.createElement("span");
  num.textContent = pct + "%";
  row.append(lbl, rail, num);
  postHost.appendChild(row);
}});

const radarHost = document.getElementById("radar-list");
if (!MODEL.negative_space.history_turns) {{
  const note = document.createElement("div");
  note.className = "why-line";
  note.textContent = "Pass --history or --tree to highlight unwalked move-family blind spots.";
  radarHost.appendChild(note);
}} else {{
  MODEL.negative_space.blind_spots.slice(0, 4).forEach((g) => {{
    const pct = Math.min(100, Math.round(g.deficit_score * 65));
    const row = document.createElement("div");
    row.className = "meter";
    const lbl = document.createElement("span");
    lbl.className = "meter-name";
    lbl.textContent = `${{g.move_family}} (${{g.turns_since_seen}}t)`;
    const rail = document.createElement("div");
    rail.className = "meter-rail";
    const fill = document.createElement("div");
    fill.className = "meter-bar warn";
    fill.style.width = pct + "%";
    rail.appendChild(fill);
    const num = document.createElement("span");
    num.textContent = `+${{g.boost_applied.toFixed(2)}}`;
    row.append(lbl, rail, num);
    radarHost.appendChild(row);
  }});
}}

function makeBranch(node) {{
  const box = document.createElement("div");
  box.className = "branch";
  box.tabIndex = 0;
  box.setAttribute("role", "treeitem");

  const top = document.createElement("div");
  top.className = "branch-top";
  const left = document.createElement("div");
  const idStrong = document.createElement("strong");
  idStrong.textContent = node.node_id + " ";
  const famTag = document.createElement("span");
  famTag.className = "tag";
  famTag.textContent = `${{node.move_family}} (${{node.legacy_move}})`;
  const lensTag = document.createElement("span");
  lensTag.className = "tag";
  lensTag.textContent = `${{node.persona}} · ${{node.persona_lens}}`;
  left.append(idStrong, famTag, " ", lensTag);
  if (node.negative_space_boost > 0.12) {{
    const spot = document.createElement("span");
    spot.className = "tag spot";
    spot.textContent = `blind-spot +${{node.negative_space_boost.toFixed(2)}}`;
    left.append(" ", spot);
  }}

  const right = document.createElement("span");
  right.className = "tag prob";
  right.textContent = `p=${{(node.p * 100).toFixed(1)}}% · path ${{(node.path_p * 100).toFixed(1)}}%`;
  top.append(left, right);

  const askEl = document.createElement("div");
  askEl.className = "ask-line";
  askEl.textContent = node.ask;

  const expEl = document.createElement("p");
  expEl.className = "expect-line";
  expEl.textContent = "Forecast: " + node.expect;

  const whyEl = document.createElement("p");
  whyEl.className = "why-line";
  whyEl.textContent = "Why: " + node.why;

  box.append(top, askEl, expEl, whyEl);

  if (node.children && node.children.length) {{
    const kids = document.createElement("div");
    kids.className = "kids";
    node.children.forEach((c) => kids.appendChild(makeBranch(c)));
    box.appendChild(kids);
    box.addEventListener("click", (ev) => {{
      ev.stopPropagation();
      kids.classList.toggle("collapsed");
    }});
  }}
  return box;
}}

const treeHost = document.getElementById("tree-host");
MODEL.children.forEach((n) => treeHost.appendChild(makeBranch(n)));
document.getElementById("act-open-all").addEventListener("click", () => {{
  document.querySelectorAll(".kids").forEach((el) => el.classList.remove("collapsed"));
}});
document.getElementById("act-top-only").addEventListener("click", () => {{
  document.querySelectorAll(".kids").forEach((el) => el.classList.add("collapsed"));
}});
</script>
</body>
</html>
"""


# ---- 3-Way Held-Out Historical Backtest (Incumbent vs Blind Phase-A vs Integrated Challenger) ----

def incumbent_predict(state_text: str) -> dict[str, Any]:
    """Charitable data-driven predictor using ONLY origin/master moves.csv, personas.csv, contexts.csv, and nodes.csv."""
    moves_rows = terrain.rd("moves")
    personas_rows = terrain.rd("personas")
    contexts_rows = terrain.rd("contexts")
    journeys_rows = terrain.rd("journeys")
    checks_rows = terrain.rd("checks")
    nodes_rows = [r for r in terrain.rd("nodes") if r.get("move") in LEGACY_MOVE_TO_FAMILY]

    norm = _clean_lower(state_text)
    tok_set = {w.lower() for w in _words(norm) if w.lower() not in SKIP_TOKENS}

    move_weights: dict[str, float] = {r["move"]: float(r["prior"]) for r in moves_rows}
    move_says: dict[str, str] = {r["move"]: f"{r['says']} ({r['source']})" for r in moves_rows}
    journey_blob = " ".join(f"{j['ideal']} {j['past_ideal']}" for j in journeys_rows)
    checks_blob = " ".join(f"{c['says']} {c['why']}" for c in checks_rows)

    # Persona leans matching
    for pr in personas_rows:
        p_words = {w.lower() for w in _words(pr["who"] + " " + pr["words"]) if len(w) >= 4}
        overlap = len(tok_set & p_words)
        if overlap:
            for lm in pr["leans"].split("|"):
                lm = lm.strip()
                if lm in move_weights:
                    move_weights[lm] *= 1.0 + 0.18 * min(overlap, 3)

    # Context boundary hits boost cross/leap
    ctx_matched = 0
    for cr in contexts_rows:
        c_words = {w.lower() for w in _words(cr["context"] + " " + cr["what it brings"]) if len(w) >= 4}
        if tok_set & c_words:
            ctx_matched += 1
    if ctx_matched >= 2:
        move_weights["cross"] *= 1.45
        move_weights["leap"] *= 1.30

    # Nearest historical nodes in nodes.csv boost their observed moves and supply example templates
    best_node_by_move: dict[str, tuple[int, dict[str, str]]] = {}
    for nr in nodes_rows:
        n_words = {w.lower() for w in _words(nr["ask"] + " " + nr["expect"]) if len(w) >= 4 and w.lower() not in SKIP_TOKENS}
        sim = len(tok_set & n_words)
        mv = nr["move"]
        if sim > 0:
            move_weights[mv] *= 1.0 + 0.08 * min(sim, 3)
        prev = best_node_by_move.get(mv)
        if prev is None or sim > prev[0]:
            best_node_by_move[mv] = (sim, nr)

    tot_w = sum(move_weights.values()) or 1.0
    move_probs = {mv: val / tot_w for mv, val in move_weights.items()}

    fam_probs = {fam: 0.0 for fam in MOVE_FAMILIES}
    for mv, mp in move_probs.items():
        fam_probs[LEGACY_MOVE_TO_FAMILY[mv]] += mp
    fam_probs = {fam: round(val, 4) for fam, val in fam_probs.items()}

    # Empirical parent->child move frequencies from nodes.csv for depth-2 expansion
    by_id = {r["id"]: r for r in nodes_rows}
    trans_counts: dict[str, dict[str, int]] = {}
    for nr in nodes_rows:
        par = by_id.get(nr["parent"])
        if par:
            trans_counts.setdefault(par["move"], {})
            trans_counts[par["move"]][nr["move"]] = trans_counts[par["move"]].get(nr["move"], 0) + 1

    salient = [w for w in _words(state_text) if w.lower() not in SKIP_TOKENS and len(w) >= 3][:4]
    subj = " ".join(salient) if salient else "this feature"

    ranked_moves = sorted(move_probs.items(), key=lambda kv: -kv[1])[:6]
    top6_sum = sum(p for _, p in ranked_moves) or 1.0

    children: list[dict[str, Any]] = []
    for mv, mp in ranked_moves:
        ex_row = best_node_by_move.get(mv, (0, {}))[1]
        extra = ""
        if mv in ("leap", "cross"):
            extra = " " + journey_blob
        elif mv in ("compare", "why"):
            extra = " " + checks_blob
        ask_txt = f"[{mv}] On {subj}: {move_says[mv]} {ex_row.get('ask', '')}"
        exp_txt = f"{ex_row.get('expect', '')}{extra}"
        p1 = round(mp / top6_sum, 4)

        # Depth-2 children from empirical transitions
        t_map = trans_counts.get(mv, {})
        if t_map:
            top_kids = sorted(t_map.items(), key=lambda kv: -kv[1])[:3]
        else:
            top_kids = [(km, 1) for km, _ in ranked_moves if km != mv][:3]
        k_sum = sum(cnt for _, cnt in top_kids) or 1.0
        d2_kids = [
            {
                "move_family": LEGACY_MOVE_TO_FAMILY[km],
                "move_id": km,
                "ask": f"[{km}] On {subj}: {move_says[km]}",
                "why": "",
                "expect": best_node_by_move.get(km, (0, {}))[1].get("expect", ""),
                "p": round(cnt / k_sum, 4),
                "path_p": round(p1 * (cnt / k_sum), 4),
            }
            for km, cnt in top_kids
        ]
        children.append(
            {
                "move_family": LEGACY_MOVE_TO_FAMILY[mv],
                "move_id": mv,
                "ask": ask_txt,
                "why": "",
                "expect": exp_txt,
                "p": p1,
                "path_p": p1,
                "children": d2_kids,
            }
        )

    return {
        "subject": subj,
        "family_probs": fam_probs,
        "family_entropy_norm": _entropy_normalized(fam_probs),
        "top5_distinct_families": len({c["move_family"] for c in children[:5]}),
        "children": children,
    }


def _ngrams(text: str, n: int = 5) -> set[tuple[str, ...]]:
    toks = [w.lower() for w in _words(text)]
    if len(toks) < n:
        return set()
    return {tuple(toks[i : i + n]) for i in range(len(toks) - n + 1)}


def verify_zero_leakage(episodes: list[dict[str, str]], blind_dir: Path | None = None) -> None:
    """Assert zero 5-word n-gram overlap between held-out Will asks and any template or nodes.csv row."""
    template_blobs: list[tuple[str, str]] = []
    for table_name in ("move_grammar", "state_signals", "persona_lenses", "anti_cliche", "nodes"):
        for r in terrain.rd(table_name):
            if None in r:
                raise ValueError(f"Unquoted extra comma in {table_name}.csv: {r}")
            template_blobs.append((table_name, " ".join(str(v) for v in r.values())))

    if blind_dir and (blind_dir / "rows").is_dir():
        for csv_path in sorted((blind_dir / "rows").glob("*.csv")):
            template_blobs.append((f"blind:{csv_path.name}", csv_path.read_text(encoding="utf-8")))

    corpus_ngrams: dict[tuple[str, ...], str] = {}
    for src_name, blob in template_blobs:
        for ng in _ngrams(blob, n=5):
            corpus_ngrams.setdefault(ng, src_name)

    for ep in episodes:
        for ng in _ngrams(ep["will_actual_ask"], n=5):
            if ng in corpus_ngrams:
                phrase = " ".join(ng)
                raise AssertionError(
                    f"Held-out leakage detected on {ep['episode_id']}: 5-gram {phrase!r} found in {corpus_ngrams[ng]}"
                )


def verify_blind_sha256(blind_dir: Path, manifest_path: Path) -> int:
    """Verify every SHA-256 entry in the Phase-A freeze manifest matches disk byte-for-byte."""
    verified = 0
    for raw_line in manifest_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        expected_hash, rel_path = line.split(None, 1)
        target = blind_dir / rel_path.strip()
        actual_hash = hashlib.sha256(target.read_bytes()).hexdigest().lower()
        if actual_hash != expected_hash.lower():
            raise AssertionError(f"SHA-256 mismatch on {rel_path}: expected {expected_hash}, got {actual_hash}")
        verified += 1
    if verified == 0:
        raise AssertionError(f"No SHA-256 hashes found in {manifest_path}")
    return verified


def _branch_matches_episode(
    branch: dict[str, Any],
    episode: dict[str, str],
    subject_tokens: set[str],
) -> bool:
    if branch["move_family"] != episode["true_move_family"]:
        return False

    # Strip tokens echoed from {subject} so matching requires true tactical move intent
    combined = f"{branch.get('ask', '')} {branch.get('expect', '')} {branch.get('why', '')}"
    cand_words = {
        w.lower()
        for w in _words(combined)
        if w.lower() not in SKIP_TOKENS and w.lower() not in subject_tokens and len(w) >= 3
    }
    norm_cand = " ".join(sorted(cand_words))

    cues = list(_pipe_items(episode["intent_cues"]))
    ask_stems = [
        w.lower()
        for w in _words(episode["will_actual_ask"])
        if w.lower() not in SKIP_TOKENS and w.lower() not in subject_tokens and len(w) >= 5
    ]

    matched_concepts: set[str] = set()
    for cue in cues:
        if _cue_matches(norm_cand, cand_words, cue):
            matched_concepts.add(cue)
    for stem in ask_stems:
        root = stem[:5]
        if _cue_matches(norm_cand, cand_words, root):
            matched_concepts.add(root)

    return len(matched_concepts) >= 2


def score_prediction(pred: dict[str, Any], episode: dict[str, str]) -> dict[str, Any]:
    true_fam = episode["true_move_family"]
    subj_tokens = {w.lower() for w in _words(pred.get("subject", "")) if len(w) >= 3}
    subj_tokens |= {w.lower() for w in _words(episode["prior_state"]) if len(w) >= 4}

    d1 = pred["children"]
    top1_fam = d1[0]["move_family"] if d1 else ""
    top1_acc = 1 if top1_fam == true_fam else 0

    fam_hit3 = 1 if any(b["move_family"] == true_fam for b in d1[:3]) else 0
    fam_hit5 = 1 if any(b["move_family"] == true_fam for b in d1[:5]) else 0

    hit3_d1 = 1 if any(_branch_matches_episode(b, episode, subj_tokens) for b in d1[:3]) else 0
    hit5_d1 = 1 if any(_branch_matches_episode(b, episode, subj_tokens) for b in d1[:5]) else 0

    # Also check top-5 across depth <= 2 ranked by path_p (as specified in seal: top-5 branches at depth <= 2)
    flat_d12: list[dict[str, Any]] = []
    for b in d1:
        flat_d12.append(b)
        for ch in b.get("children", []):
            flat_d12.append(ch)
    flat_d12.sort(key=lambda x: -float(x.get("path_p", x.get("p", 0.0))))
    hit5_tree = 1 if (hit5_d1 or any(_branch_matches_episode(b, episode, subj_tokens) for b in flat_d12[:5])) else 0

    f_probs = pred["family_probs"]
    brier = sum((float(f_probs.get(fam, 0.0)) - (1.0 if fam == true_fam else 0.0)) ** 2 for fam in MOVE_FAMILIES)

    return {
        "episode_id": episode["episode_id"],
        "true_family": true_fam,
        "pred_top1_family": top1_fam,
        "pred_top1_move": d1[0].get("move_id", "") if d1 else "",
        "true_family_p": round(float(f_probs.get(true_fam, 0.0)), 4),
        "top1_acc": top1_acc,
        "family_hit_at_3": fam_hit3,
        "family_hit_at_5": fam_hit5,
        "hit_at_3": hit3_d1,
        "hit_at_5": hit5_tree,
        "brier": round(brier, 4),
        "entropy_norm": round(float(pred["family_entropy_norm"]), 4),
        "distinct_top5": int(pred["top5_distinct_families"]),
    }


def _load_blind_module(blind_dir: Path) -> Any:
    mod_path = blind_dir / "blind_terrain.py"
    spec = importlib.util.spec_from_file_location("blind_terrain_phase_a", mod_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load {mod_path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["blind_terrain_phase_a"] = mod
    spec.loader.exec_module(mod)
    return mod


def run_backtest(
    blind_dir: Path | None = None,
    manifest_path: Path | None = None,
    write_csv: bool = False,
) -> dict[str, Any]:
    episodes = terrain.rd("heldout_will_asks")
    for ep in episodes:
        if None in ep or ep.get("true_move_family") not in MOVE_FAMILIES:
            raise ValueError(f"Malformed row in heldout_will_asks.csv: {ep}")
    if len(episodes) < 14:
        raise ValueError(f"Expected >= 14 held-out episodes, got {len(episodes)}")

    verify_zero_leakage(episodes, blind_dir=blind_dir)
    sha_count = 0
    if blind_dir is not None and manifest_path is not None and manifest_path.is_file():
        sha_count = verify_blind_sha256(blind_dir, manifest_path)

    catalog = load_catalog()

    # Load frozen Phase-A blind build live if blind_dir supplied, else reuse committed blind_phase_a rows
    blind_mod = None
    blind_tables = None
    cached_blind_rows: dict[str, dict[str, Any]] = {}
    if blind_dir is not None and (blind_dir / "blind_terrain.py").is_file():
        blind_mod = _load_blind_module(blind_dir)
        blind_tables = blind_mod.load_tables(blind_dir)
    else:
        res_path = Path(terrain.ROWS) / "backtest_results.csv"
        if res_path.is_file():
            for r in terrain.rd("backtest_results"):
                if r["engine"] == "blind_phase_a":
                    cached_blind_rows[r["episode_id"]] = {
                        "engine": "blind_phase_a",
                        "episode_id": r["episode_id"],
                        "true_family": r["true_family"],
                        "pred_top1_family": r["pred_top1_family"],
                        "pred_top1_move": r["pred_top1_move"],
                        "true_family_p": float(r["true_family_p"]),
                        "top1_acc": int(r["top1_acc"]),
                        "family_hit_at_3": int(r.get("family_hit_at_3", r["hit_at_3"])),
                        "family_hit_at_5": int(r.get("family_hit_at_5", r["hit_at_5"])),
                        "hit_at_3": int(r["hit_at_3"]),
                        "hit_at_5": int(r["hit_at_5"]),
                        "brier": float(r["brier"]),
                        "entropy_norm": float(r["entropy_norm"]),
                        "distinct_top5": int(r["distinct_top5"]),
                    }

    all_rows: list[dict[str, Any]] = []
    ablation_no_neg: list[dict[str, Any]] = []
    history_stream: list[str] = []

    for ep in episodes:
        recent = history_stream[-4:]

        # 1. Incumbent (origin/master rows)
        inc_pred = incumbent_predict(ep["prior_state"])
        inc_sc = score_prediction(inc_pred, ep)
        all_rows.append({"engine": "incumbent_master", **inc_sc})

        # 2. Blind Phase-A Build
        if blind_mod is not None:
            b_res = blind_mod.expand_terrain(
                state_text=ep["prior_state"],
                recent_history=recent,
                tables=blind_tables,
                max_depth=2,
            )
            b_sc = score_prediction(b_res.to_dict(), ep)
            all_rows.append({"engine": "blind_phase_a", **b_sc})
        elif ep["episode_id"] in cached_blind_rows:
            all_rows.append(cached_blind_rows[ep["episode_id"]])

        # 3. Integrated Challenger (with U9 Negative-Space Detector)
        ch_res = expand_terrain(
            state_text=ep["prior_state"],
            recent_history=recent,
            catalog=catalog,
            max_depth=2,
            use_negative_space=True,
        )
        ch_sc = score_prediction(ch_res.to_dict(), ep)
        all_rows.append({"engine": "challenger_integrated", **ch_sc})

        # Ablation: Challenger without U9 Negative-Space Detector
        ch_noneg = expand_terrain(
            state_text=ep["prior_state"],
            recent_history=recent,
            catalog=catalog,
            max_depth=2,
            use_negative_space=False,
        )
        ablation_no_neg.append(score_prediction(ch_noneg.to_dict(), ep))

        history_stream.append(f"{ep['prior_state']} {ep['will_actual_ask']}")

    if write_csv:
        fields = (
            "engine", "episode_id", "true_family", "pred_top1_family", "pred_top1_move",
            "true_family_p", "top1_acc", "family_hit_at_3", "family_hit_at_5",
            "hit_at_3", "hit_at_5", "brier", "entropy_norm", "distinct_top5",
        )
        out_path = Path(terrain.ROWS) / "backtest_results.csv"
        with out_path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
            w.writeheader()
            for r in all_rows:
                w.writerow(r)

    def _summarize(rows_subset: list[dict[str, Any]]) -> dict[str, float]:
        cnt = len(rows_subset)
        if not cnt:
            return {}
        return {
            "episodes": cnt,
            "top1_acc": round(sum(int(r["top1_acc"]) for r in rows_subset) / cnt, 4),
            "family_hit_at_3": round(sum(int(r["family_hit_at_3"]) for r in rows_subset) / cnt, 4),
            "family_hit_at_5": round(sum(int(r["family_hit_at_5"]) for r in rows_subset) / cnt, 4),
            "hit_at_3": round(sum(int(r["hit_at_3"]) for r in rows_subset) / cnt, 4),
            "hit_at_5": round(sum(int(r["hit_at_5"]) for r in rows_subset) / cnt, 4),
            "brier": round(sum(float(r["brier"]) for r in rows_subset) / cnt, 4),
            "entropy_norm": round(sum(float(r["entropy_norm"]) for r in rows_subset) / cnt, 4),
            "distinct_top5": round(sum(int(r["distinct_top5"]) for r in rows_subset) / cnt, 4),
        }

    engines_present = []
    for eng in ("incumbent_master", "blind_phase_a", "challenger_integrated"):
        sub = [r for r in all_rows if r["engine"] == eng]
        if sub:
            engines_present.append((eng, _summarize(sub)))

    summary = {eng: stats for eng, stats in engines_present}
    summary["challenger_no_negative_space"] = _summarize(ablation_no_neg)
    return {
        "episodes_count": len(episodes),
        "blind_sha256_files_verified": sha_count,
        "summary": summary,
        "rows": all_rows,
    }


def cli(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == "predict":
        ap = argparse.ArgumentParser(prog="terrain.py predict")
        ap.add_argument("state", help="Current artifact, commit, or discussion state.")
        ap.add_argument("--history", action="append", default=[], help="Recent turn history (repeatable).")
        ap.add_argument("--tree", default=None, help="Existing nodes.csv tree name (e.g. groovy, studio) for blind-spot detection.")
        ap.add_argument("--depth", type=int, default=3, help="Tree expansion depth (1..3).")
        ap.add_argument("--no-negative-space", action="store_true", help="Disable U9 negative-space detector.")
        ap.add_argument("--html", type=Path, help="Write interactive HTML explorer.")
        ap.add_argument("--json", type=Path, help="Write JSON prediction output.")
        ns = ap.parse_args(argv[1:])
        res = expand_terrain(
            state_text=ns.state,
            recent_history=ns.history,
            tree_name=ns.tree,
            max_depth=ns.depth,
            use_negative_space=not ns.no_negative_space,
        )
        if ns.html:
            ns.html.parent.mkdir(parents=True, exist_ok=True)
            ns.html.write_text(draw_prediction_html(res), encoding="utf-8")
        if ns.json:
            ns.json.parent.mkdir(parents=True, exist_ok=True)
            ns.json.write_text(json.dumps(res.to_dict(), indent=2), encoding="utf-8")
        if not ns.html and not ns.json:
            print(json.dumps(res.to_dict(), indent=2))
        return 0

    if cmd == "backtest":
        ap = argparse.ArgumentParser(prog="terrain.py backtest")
        ap.add_argument("--blind-dir", type=Path, default=None, help="Optional Phase-A blind build directory.")
        ap.add_argument("--sha256-manifest", type=Path, default=None, help="Optional SHA-256 freeze manifest to verify.")
        ap.add_argument("--write", action="store_true", help="Write per-episode results to rows/backtest_results.csv.")
        ns = ap.parse_args(argv[1:])
        report = run_backtest(
            blind_dir=ns.blind_dir,
            manifest_path=ns.sha256_manifest,
            write_csv=ns.write,
        )
        print(json.dumps({"episodes_count": report["episodes_count"],
                          "blind_sha256_files_verified": report["blind_sha256_files_verified"],
                          "summary": report["summary"]}, indent=2))
        return 0

    print(__doc__)
    return 1


if __name__ == "__main__":
    raise SystemExit(cli(sys.argv[1:]))
