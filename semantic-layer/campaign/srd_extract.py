# SPDX-License-Identifier: Apache-2.0
# DERPYbase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Extract the SRD 5.2.1 rows the campaign Studio needs (DRAFT).

Reads an unpacked copy of the npm package @opencharacter/5e-srd-5.2 (CC-BY-4.0), which carries the SRD 5.2.1 text
as YAML records plus an English string table, and writes srd_subset.json: wizard spells of levels 0 to 2, cleric
and druid spells of levels 0 and 1 (for Magic Initiate), every SRD feat, the wizard features a level-4 Evoker
touches, the Sage background, and the monsters the sample campaign meets. Nothing outside the SRD is added.

    python srd_extract.py /path/to/package > srd_subset.json

The SRD text is reproduced under CC-BY-4.0; the attribution travels inside the output file (ATTRIBUTION below).
It was not compared line by line with Wizards of the Coast's PDF, which this container could not reach.
"""
import json
import os
import sys

import yaml

ATTRIBUTION = ("This work includes material from the System Reference Document 5.2.1 (\"SRD 5.2.1\") by Wizards of "
               "the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative "
               "Commons Attribution 4.0 International License, available at "
               "https://creativecommons.org/licenses/by/4.0/legalcode.")
MONSTERS = ["bandit", "spy", "swarm-of-rats", "darkmantle", "bandit-captain", "tough", "merrow", "reef-shark",
            "specter", "will-o-wisp", "invisible-stalker"]
FEATURES = ["spellcasting", "ability-score-improvement", "evocation-savant", "potent-cantrip", "arcane-recovery",
            "ritual-adept", "scholar", "memorize-spell"]
KEEP = ["level", "school", "classes", "castingTime", "rangeKind", "range", "concentration", "ritual", "durationUnit",
        "durationAmount", "save", "damageType", "damage", "areaShape", "areaSize", "category", "attack"]


def main(pkg):
    txt = json.load(open(os.path.join(pkg, "dist", "i18n", "en.json"), encoding="utf-8"))
    credit = yaml.safe_load(open(os.path.join(pkg, "pack.yaml"), encoding="utf-8"))
    assert credit["license"] == "CC-BY-4.0", "refusing: the pack is not CC-BY-4.0"
    load = lambda kind, key: yaml.safe_load(open(os.path.join(pkg, "content", kind, key + ".yaml"), encoding="utf-8"))
    out = {"attribution": ATTRIBUTION, "source": "npm @opencharacter/5e-srd-5.2 %s (SRD 5.2.1 text, CC-BY-4.0)" % credit["version"],
           "spells": [], "feats": [], "features": [], "monsters": [], "backgrounds": []}
    for f in sorted(os.listdir(os.path.join(pkg, "content", "spells"))):
        r = load("spells", f[:-5]); fl = r.get("fields", {})
        cls = [c.replace("classes.", "") for c in fl.get("classes", [])]
        lv = fl.get("level", 9)
        if not (("wizard" in cls and lv <= 2) or (("cleric" in cls or "druid" in cls) and lv <= 1)):
            continue
        key = r["id"].split(".", 1)[1]
        row = {"key": key, "name": txt["spells.%s.name" % key], "text": txt.get("spells.%s.description" % key, "")}
        row.update({k: (cls if k == "classes" else fl[k]) for k in KEEP if k in fl})
        out["spells"].append(row)
    for f in sorted(os.listdir(os.path.join(pkg, "content", "feats"))):
        r = load("feats", f[:-5]); key = r["id"].split(".", 1)[1]
        out["feats"].append({"key": key, "name": txt["feats.%s.name" % key], "category": r.get("fields", {}).get("category"),
                             "repeatable": bool(r.get("repeatable")), "prerequisites": [p["when"] for p in r.get("prerequisites", [])],
                             "text": txt.get("feats.%s.description" % key, "")})
    for key in FEATURES:
        out["features"].append({"key": key, "name": txt["features.wizard.%s.name" % key], "text": txt["features.wizard.%s.description" % key]})
    out["backgrounds"].append({"key": "sage", "name": txt["backgrounds.sage.name"], "text": txt.get("backgrounds.sage.description", "")})
    for key in MONSTERS:
        r = load("monsters", key); fl = r["fields"]
        traits = [{"name": txt[k], "text": txt.get(k[:-5] + ".description", "")} for k in txt
                  if k.startswith("monsters.%s." % key) and k.endswith(".name") and k != "monsters.%s.name" % key]
        out["monsters"].append({"key": key, "name": txt["monsters.%s.name" % key], "type": fl.get("creatureType"), "size": fl.get("size"),
                                "ac": fl.get("ac"), "hp": fl.get("hp"), "cr": fl.get("cr"), "traits": traits})
    json.dump(out, sys.stdout, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1])
