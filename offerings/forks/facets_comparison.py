#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""U9 fork comparison: One Home, Many Bundles vs Pure Capability Facets (no primary homes).

Reads the real catalog rows (offerings/rows/*.csv) and compares both overlap strategies
quantitatively on all non-workshop components so the alternative is kept as measured data.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OFFERINGS_DIR = os.path.normpath(os.path.join(HERE, ".."))
if OFFERINGS_DIR not in sys.path:
    sys.path.insert(0, OFFERINGS_DIR)

import catalog  # noqa: E402


def compare(root=catalog.DEFAULT_ROOT):
    cat = catalog.load_catalog(root)
    user_comps = [c for c in cat["components"] if c["primary_offering"] != "workshop"]
    user_offs = [o["id"] for o in cat["offerings"] if o["kind"] != "internal"]

    # Map every component to all offerings it touches (home + bundles)
    memberships = {c["id"]: {c["primary_offering"]} for c in user_comps}
    for b in cat["bundles"]:
        if b["component_id"] in memberships and b["offering_id"] in user_offs:
            memberships[b["component_id"]].add(b["offering_id"])

    total = len(user_comps)
    multi = [cid for cid, offs in sorted(memberships.items()) if len(offs) >= 2]
    max_deg = max((len(offs) for offs in memberships.values()), default=0)

    # Under One Home, Many Bundles:
    #   - Every component has exactly 1 owning home (0 ambiguous owners)
    #   - Each offering page lists only owned rows in its primary table (sum == total)
    #     plus compact "Also bundled" cross-references (sum == len(bundles))
    ohmb_primary_cards = total
    ohmb_crossrefs = sum(len(offs) - 1 for offs in memberships.values())

    # Under Pure Capability Facets (no primary home; every offering is just a saved tag query):
    #   - Every component touching >=2 offerings has ambiguous ownership (who owns README/tests/issues?)
    #   - Every offering page duplicates full cards for all matching components
    facets_ambiguous = len(multi)
    facets_full_cards = sum(len(offs) for offs in memberships.values())
    bloat_ratio = round(facets_full_cards / total, 2) if total else 0.0

    # Discovery strength: how many cross-cutting slices exist by layer/kind regardless of home?
    layers = sorted({c["layer"] for c in user_comps})

    return {
        "user_components": total,
        "multi_offering_components": len(multi),
        "multi_offering_pct": round(100.0 * len(multi) / total, 1) if total else 0.0,
        "max_offerings_per_component": max_deg,
        "one_home_many_bundles": {
            "ambiguous_owners": 0,
            "primary_cards_across_pages": ohmb_primary_cards,
            "bundled_crossrefs": ohmb_crossrefs,
        },
        "pure_capability_facets": {
            "ambiguous_owners": facets_ambiguous,
            "full_cards_across_pages": facets_full_cards,
            "card_bloat_ratio": bloat_ratio,
        },
        "distinct_layers": len(layers),
        "most_shared": sorted(
            [(cid, sorted(offs)) for cid, offs in memberships.items() if len(offs) >= 3],
            key=lambda kv: (-len(kv[1]), kv[0]),
        ),
    }


def main():
    r = compare()
    print(
        "U9 comparison on %d user-facing components (%d multi-offering = %.1f%%, max degree %d):"
        % (r["user_components"], r["multi_offering_components"], r["multi_offering_pct"], r["max_offerings_per_component"])
    )
    oh = r["one_home_many_bundles"]
    pf = r["pure_capability_facets"]
    print(
        "  One Home, Many Bundles : ambiguous_owners=%d, primary_cards=%d, crossrefs=%d"
        % (oh["ambiguous_owners"], oh["primary_cards_across_pages"], oh["bundled_crossrefs"])
    )
    print(
        "  Pure Capability Facets : ambiguous_owners=%d (%.1f%%), full_cards=%d (%.2fx bloat)"
        % (pf["ambiguous_owners"], r["multi_offering_pct"], pf["full_cards_across_pages"], pf["card_bloat_ratio"])
    )
    print("  Most shared (3+ doorways):")
    for cid, offs in r["most_shared"]:
        print("    %-16s -> %s" % (cid, ", ".join(offs)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
