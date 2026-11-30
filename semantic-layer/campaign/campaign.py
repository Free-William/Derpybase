# SPDX-License-Identifier: Apache-2.0
# DERPYbase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The campaign Studio's store and rules (DRAFT): a level-up advisor built on a semantic layer.

Design: docs/15-studio-campaign.md. Status: proposed; written and run by one Claude thread; not reviewed.

The store is the Campaign Wiki starter's sample (Captain Vell, Mira, Saltmere) grown to nine sessions, plus the
SRD 5.2.1 rows in srd_subset.json. Everything about the campaign is invented. Rules content comes only from the SRD.

What this module does, in the order the Studio does it:
  1. rows():         the store as DERPY rows (entity, attr, value, source, origin, approval, session, scope, status).
  2. visible():      the knowledge-scope filter. It runs FIRST, before anything is ranked or shown (Campaign Wiki
                     refusal: GM secrets never reach a player's view; a rumour is not canon).
  3. eligible_*():   prerequisites from the SRD rows, checked against the character sheet at the new level.
  4. rank():         "would it have helped?": options linked to the problems the party actually hit, counting only
                     what the viewer may see, and only canon unless rumours are switched on (they never score).
  5. gate():         a level-up is a proposal. Six checks, each with a known-bad input in test_campaign.py.
  6. apply():        an approved level-up adds dated rows beside the level-3 rows; nothing is overwritten.

    python campaign.py > campaign_store.json      # the Studio's data; embed.py puts it into studio-campaign.html
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRD = json.load(open(os.path.join(HERE, "srd_subset.json"), encoding="utf-8"))
SPELL = {s["key"]: s for s in SRD["spells"]}
FEAT = {f["key"]: f for f in SRD["feats"]}
MON = {m["key"]: m for m in SRD["monsters"]}

CAMPAIGN = "The Saltmere Light"
VIEWER = "tamsin"           # the player asking for help
NEW_LEVEL = 4

# ------------------------------------------------------------------ the party (invented)
PARTY = {
    "tamsin": {"name": "Tamsin Reed", "player": "you", "summary": "Gnome wizard (Evoker), Sage background"},
    "mira": {"name": "Mira", "player": "Jo", "summary": "Halfling rogue"},
    "brannoc": {"name": "Brannoc", "player": "Sam", "summary": "Goliath fighter"},
    "ada": {"name": "Sister Ada", "player": "Priya", "summary": "Human cleric"},
}

# Tamsin's sheet at level 3. Each value carries the session it was set in. Level 1 = session 0 (character creation).
SHEET = [
    ("name", "Tamsin Reed", 0), ("species", "Gnome", 0), ("class", "Wizard", 0), ("background", "Sage", 0),
    ("subclass", "Evoker", 5), ("level", 3, 5),
    ("str", 8, 0), ("dex", 12, 0), ("con", 15, 0), ("int", 17, 0), ("wis", 12, 0), ("cha", 10, 0),
    ("hp_max", 20, 5), ("ac", 11, 0), ("gold_gp", 140, 9),
    ("feat", "magic-initiate:wizard", 0),   # from the Sage background (SRD 5.2.1)
    ("fighting_style", "none", 0),
]
CANTRIPS = [("fire-bolt", "class", 0), ("light", "class", 0), ("mage-hand", "class", 0),
            ("prestidigitation", "magic-initiate:wizard", 0), ("minor-illusion", "magic-initiate:wizard", 0)]
SPELLBOOK = [("detect-magic", "level 1", 0), ("mage-armor", "level 1", 0), ("magic-missile", "level 1", 0),
             ("sleep", "level 1", 0), ("thunderwave", "level 1", 0), ("shield", "level 1", 0),
             ("burning-hands", "level 2", 3), ("fog-cloud", "level 2", 3),
             ("web", "level 3", 5), ("knock", "level 3", 5),
             ("scorching-ray", "Evocation Savant", 5), ("gust-of-wind", "Evocation Savant", 5)]
ALWAYS_PREPARED = [("find-familiar", "magic-initiate:wizard", 0)]
SLOTS_BY_LEVEL = {3: {1: 4, 2: 2}, 4: {1: 4, 2: 3}}          # SRD 5.2.1 Wizard Features table
CANTRIPS_BY_LEVEL = {3: 3, 4: 4}
PREPARED_BY_LEVEL = {3: 6, 4: 7}

SESSIONS = [
    (1, "2026-08-08", "The Gull's Rest", "The party meets Captain Vell, who says the lighthouse keeper vanished a month ago."),
    (2, "2026-08-22", "Rooftops at the docks", "Mira lifts a brass key from Vell. Smugglers bolt across the rooftops; the spy gets away."),
    (3, "2026-09-05", "Saltmere", "The keeper's sister says he never left the lighthouse. The Saltmere sighting is disproved."),
    (4, "2026-09-19", "The sea caves", "Darkmantles drop from the ceiling in the dark. Nobody acts in the first round."),
    (5, "2026-10-03", "Smugglers' cove", "Ambush on the jetty. Tamsin drops to 0 HP; Ada is out of healing. Tamsin reaches level 3."),
    (6, "2026-10-17", "The ledger", "A ledger in Primordial costs the party a day. A Spell Scroll turns up in the strongbox."),
    (7, "2026-10-31", "The reef at low tide", "Merrow and a reef shark. The spy rows away, out of Fire Bolt range."),
    (8, "2026-11-14", "The lamp room", "A specter in the lighthouse. It shrugs off most of the party's damage."),
    (9, "2026-11-28", "Marsh lights", "Will-o'-wisps vanish and reappear around the party on the causeway."),
]

ENCOUNTERS = [
    # id, session, title, place, foes [(monster, count)], outcome, rounds, tamsin lowest hp
    ("e2", 2, "Rooftop chase", "Saltmere docks", [("bandit", 3), ("spy", 1)], "two bandits caught; spy escaped", 5, 13),
    ("e3", 3, "Cellar rats", "Under the Gull's Rest", [("swarm-of-rats", 3)], "won", 3, 14),
    ("e4", 4, "Sea caves", "Gullwing caves", [("darkmantle", 2)], "won, badly", 4, 6),
    ("e5", 5, "Jetty ambush", "Smugglers' cove", [("bandit-captain", 1), ("bandit", 5), ("tough", 1)], "won; captain fled", 6, 0),
    ("e6", 6, "The ledger", "Smugglers' cove", [], "a day lost", 0, 20),
    ("e7", 7, "Reef at low tide", "Hook Reef", [("merrow", 2), ("reef-shark", 1)], "won; spy escaped by boat", 5, 11),
    ("e8", 8, "The lamp room", "Saltmere lighthouse", [("specter", 1)], "won, slowly", 7, 5),
    ("e9", 9, "Marsh lights", "Causeway marsh", [("will-o-wisp", 2)], "won", 6, 9),
]

TAGS = {
    "fall_damage": "Took falling damage",
    "pursuit_lost": "A quarry got away on foot",
    "clustered_foes": "Many weak foes bunched together",
    "surprised": "Ambushed; acted late",
    "magical_darkness": "Magical darkness",
    "caster_downed": "Tamsin dropped or nearly dropped",
    "needed_healing": "The party ran out of healing",
    "unreadable_text": "A text nobody could read",
    "foe_escaped": "A foe escaped out of range",
    "ally_dragged": "An ally was grabbed and dragged off",
    "resistant_foe": "A foe resisted most damage types",
    "concentration_broken": "Lost concentration to a hit",
    "charmed": "Someone was charmed or whispered to",
    "invisible_foe": "Fighting something invisible",
    "fire_weakness": "Foes said to fear fire",
}

# Problems the party hit. scope: party | tamsin | mira | gm. status: canon | rumour. hp: hit points lost to it.
PROBLEMS = [
    ("p1", "e2", "pursuit_lost", "The spy ran the rooftops and was gone in two rounds.", "party", "canon", "GM recap s2", 0),
    ("p2", "e2", "fall_damage", "Tamsin fell 20 feet from a roof edge (7 damage).", "party", "canon", "GM recap s2", 7),
    ("p3", "e3", "clustered_foes", "Three rat swarms filled the cellar; Thunderwave cleared two.", "party", "canon", "GM recap s3", 6),
    ("p4", "e4", "surprised", "Darkmantles dropped first; nobody acted in round one.", "party", "canon", "GM recap s4", 6),
    ("p5", "e4", "magical_darkness", "The darkmantles' aura put out Tamsin's Light.", "party", "canon", "GM recap s4", 8),
    ("p6", "e5", "surprised", "Bandits fired from the cliff before initiative.", "party", "canon", "GM recap s5", 5),
    ("p7", "e5", "clustered_foes", "Five bandits bunched on the jetty.", "party", "canon", "GM recap s5", 0),
    ("p8", "e5", "caster_downed", "Tamsin dropped to 0 HP in round three.", "party", "canon", "GM recap s5", 15),
    ("p9", "e5", "needed_healing", "Ada was out of slots with Brannoc at 3 HP.", "party", "canon", "GM recap s5", 0),
    ("p10", "e6", "unreadable_text", "The smugglers' ledger is written in Primordial.", "party", "canon", "GM recap s6", 0),
    ("p11", "e7", "foe_escaped", "The spy rowed out of Fire Bolt range.", "party", "canon", "GM recap s7", 0),
    ("p12", "e7", "ally_dragged", "A merrow dragged Brannoc into the surf.", "party", "canon", "GM recap s7", 0),
    ("p13", "e8", "resistant_foe", "The specter resisted fire, cold and thunder.", "party", "canon", "GM recap s8", 0),
    ("p14", "e8", "concentration_broken", "Tamsin lost Fog Cloud to the specter's Life Drain.", "party", "canon", "GM recap s8", 7),
    ("p15", "e8", "caster_downed", "Life Drain cut Tamsin's HP maximum; she ended at 5 HP.", "party", "canon", "GM recap s8", 9),
    ("p16", "e8", "charmed", "The specter whispered something only Mira heard.", "mira", "canon", "GM note to Mira s8", 0),
    ("p17", "e9", "invisible_foe", "The wisps turned invisible between attacks.", "party", "canon", "GM recap s9", 11),
    ("p18", "e9", "fire_weakness", "A fisherman swears the wisps are drowned sailors who hate fire.", "party", "rumour", "fisherman, s9", 0),
    # GM-only foreshadowing: the next arc. Never in a player's view, never in a player's ranking.
    ("g1", None, "invisible_foe", "Next arc: an invisible stalker guards the Drowned Bell.", "gm", "canon", "GM prep notes", 0),
    ("g2", None, "resistant_foe", "Next arc: the bell-ringer is a ghost.", "gm", "canon", "GM prep notes", 0),
]

CLAIMS = [
    # id, session, text, status, teller, scope
    ("c1", 1, "The lighthouse keeper vanished a month ago.", "rumour", "Captain Vell", "party"),
    ("c2", 2, "The keeper was seen in Saltmere.", "disproved", "a fisherman", "party"),
    ("c3", 3, "The keeper never left the lighthouse.", "rumour", "the keeper's sister", "party"),
    ("c4", 1, "Vell is paying the smugglers.", "canon", "GM", "gm"),
    ("c5", 9, "The wisps are drowned sailors who hate fire.", "rumour", "a fisherman", "party"),
    ("c6", 3, "Short rests take 10 minutes at this table.", "house_rule", "GM", "party"),
]
LOOT = [
    # id, session, item, holder, note
    ("l1", 2, "Brass key", "mira", "Lifted from Captain Vell."),
    ("l2", 6, "Spell Scroll (Misty Step)", "tamsin", "From the smugglers' strongbox."),
    ("l3", 6, "Smugglers' ledger", "tamsin", "Written in Primordial; pages 9-12 are in a cipher."),
    ("l4", 8, "Lighthouse lens shard", "ada", "Cold to the touch."),
]

# Option -> problem-tag links: what an option would have done about a problem. Every link names the SRD text it
# rests on. origin "inferred" links were drafted by the AI and stay proposed until the GM approves them.
LINKS = [
    ("feather-fall", "fall_damage", "approved", "GM, s2 recap", "takes no damage from the fall"),
    ("misty-step", "pursuit_lost", "proposed", "inferred", "teleport up to 30 feet"),
    ("expeditious-retreat", "pursuit_lost", "proposed", "inferred", "take the Dash action as a Bonus Action"),
    ("hold-person", "pursuit_lost", "proposed", "inferred", "Humanoid ... Paralyzed condition"),
    ("hold-person", "foe_escaped", "proposed", "inferred", "Humanoid ... Paralyzed condition"),
    ("web", "pursuit_lost", "proposed", "inferred", "Restrained"),
    ("ray-of-frost", "foe_escaped", "proposed", "inferred", "Speed is reduced by 10 feet"),
    ("shatter", "clustered_foes", "approved", "GM, s5 recap", "Each creature in a 10-foot-radius Sphere"),
    ("ice-knife", "clustered_foes", "proposed", "inferred", "each creature within 5 feet of the target"),
    ("color-spray", "clustered_foes", "proposed", "inferred", "Each creature in a 15-foot Cone"),
    ("thunderwave", "clustered_foes", "approved", "GM, s3 recap", "Each creature in a 15-foot Cube"),
    ("burning-hands", "clustered_foes", "approved", "GM, s3 recap", "Each creature in a 15-foot Cone"),
    ("sleep", "clustered_foes", "proposed", "inferred", "Each creature of your choice in a 5-foot-radius Sphere"),
    ("feat:alert", "surprised", "approved", "GM, s5 recap", "add your Proficiency Bonus to the roll"),
    ("feat:skilled", "surprised", "proposed", "inferred", "proficiency in any combination of three skills (Perception)"),
    ("mirror-image", "caster_downed", "proposed", "inferred", "Three illusory duplicates"),
    ("blur", "caster_downed", "proposed", "inferred", "Disadvantage on attack rolls against you"),
    ("false-life", "caster_downed", "proposed", "inferred", "Temporary Hit Points"),
    ("shield", "caster_downed", "approved", "GM, s5 recap", "+5 bonus to AC"),
    ("mage-armor", "caster_downed", "approved", "GM, s5 recap", "base AC becomes 13 plus its Dexterity modifier"),
    ("shocking-grasp", "caster_downed", "proposed", "inferred", "it can't make Opportunity Attacks"),
    ("feat:ability-score-improvement", "caster_downed", "proposed", "inferred", "+1 Constitution: 1 more HP per level"),
    ("feat:ability-score-improvement", "concentration_broken", "proposed", "inferred", "+1 Constitution: +1 to Constitution saves"),
    ("feat:magic-initiate:cleric", "needed_healing", "proposed", "inferred", "a level 1 spell (Healing Word) ... cast it once without a spell slot"),
    ("feat:magic-initiate:druid", "needed_healing", "proposed", "inferred", "a level 1 spell (Healing Word) ... cast it once without a spell slot"),
    ("feat:magic-initiate:druid", "invisible_foe", "proposed", "inferred", "a level 1 spell (Faerie Fire): can't benefit from the Invisible condition"),
    ("comprehend-languages", "unreadable_text", "approved", "GM, s6 recap", "understand any written language that you see"),
    ("magic-missile", "resistant_foe", "approved", "GM, s8 recap", "Force damage"),
    ("protection-from-evil-and-good", "charmed", "proposed", "inferred", "can't be possessed by or gain the Charmed ... condition"),
    ("see-invisibility", "invisible_foe", "proposed", "inferred", "see creatures ... that have the Invisible condition"),
    ("flaming-sphere", "fire_weakness", "proposed", "inferred", "Fire damage"),
    ("dragons-breath", "fire_weakness", "proposed", "inferred", "Acid, Cold, Fire, Lightning, or Poison"),
]
# Links the AI drafted and a reviewer rejected, citing the SRD. Kept beside the rows (they never score).
REJECTED = [
    ("darkvision", "magical_darkness", "SRD, Darkmantle: \"Darkvision can't penetrate this area, and no light can illuminate it.\""),
    ("light", "magical_darkness", "SRD, Darkmantle: \"no light can illuminate it.\""),
    ("comprehend-languages", "unreadable_text:cipher", "SRD, Comprehend Languages: \"This spell doesn't decode symbols or secret messages.\" (Pages 9-12 of the ledger are a cipher.)"),
]

FEAT_OPTIONS = [
    # key, sub-choice, label
    ("ability-score-improvement", "int+1/con+1", "Ability Score Improvement (+1 Int, +1 Con)"),
    ("ability-score-improvement", "int+2", "Ability Score Improvement (+2 Int)"),
    ("alert", None, "Alert"),
    ("magic-initiate", "cleric", "Magic Initiate (Cleric)"),
    ("magic-initiate", "druid", "Magic Initiate (Druid)"),
    ("magic-initiate", "wizard", "Magic Initiate (Wizard)"),
    ("skilled", None, "Skilled"),
    ("savage-attacker", None, "Savage Attacker"),
    ("grappler", None, "Grappler"),
    ("archery", None, "Archery"), ("defense", None, "Defense"), ("great-weapon-fighting", None, "Great Weapon Fighting"),
    ("two-weapon-fighting", None, "Two-Weapon Fighting"),
    ("boon-of-combat-prowess", None, "Boon of Combat Prowess"), ("boon-of-dimensional-travel", None, "Boon of Dimensional Travel"),
    ("boon-of-fate", None, "Boon of Fate"), ("boon-of-irresistible-offense", None, "Boon of Irresistible Offense"),
    ("boon-of-spell-recall", None, "Boon of Spell Recall"), ("boon-of-the-night-spirit", None, "Boon of the Night Spirit"),
    ("boon-of-truesight", None, "Boon of Truesight"),
]


# The semantic layer's dictionary: one row per field people can drag. facts = which fact grains a dimension or
# filter exists on (problem: one row per problem the party hit; option: one row per feat or spell you could pick;
# match: one row per option x problem link). Sources: SHEET character sheet, LOG session log, SRD rules, GM, AI.
SEM_FIELDS = [
    # id, name, role, folder, facts or fact, source, approval, definition, how to use, caveat
    ("option", "Option", "dimension", "Level-up options", ["option", "match"], ["SRD"], "approved",
     "A feat or spell you could take at level 4, one row per SRD 5.2.1 entry (Magic Initiate once per spell list).",
     "Put it on rows with Would have helped and New coverage, then show it as cards.", "Only SRD rows exist; a feat the SRD lacks is 'not recorded'."),
    ("kind", "Pick type", "dimension", "Level-up options", ["option", "match"], ["SRD"], "approved",
     "Feat, spellbook spell (level 1+) or cantrip: the three things level 4 gives a wizard.", "Use as a filter more often than a column.", ""),
    ("level", "Spell level", "dimension", "Level-up options", ["option", "match"], ["SRD"], "approved",
     "The spell's level from its SRD row (0 = cantrip; feats have none).", "", "At level 4 you have slots up to level 2."),
    ("school", "School", "dimension", "Level-up options", ["option", "match"], ["SRD"], "approved",
     "The spell's school of magic.", "Evokers often prefer Evocation; the store never assumes it.", ""),
    ("conc", "Concentration", "dimension", "Level-up options", ["option"], ["SRD"], "approved",
     "Whether the spell needs Concentration.", "Check against Web, Fog Cloud and Sleep, which already compete for it.", ""),
    ("ritual", "Ritual", "dimension", "Level-up options", ["option"], ["SRD"], "approved",
     "Whether the spell has the Ritual tag (a wizard can cast it from the book without preparing it).", "", ""),
    ("eligible", "Eligible at level 4", "dimension", "Level-up options", ["option"], ["SRD", "SHEET"], "approved",
     "Whether the option passes its SRD prerequisites against your sheet at level 4.", "Keep ineligible rows visible: the reason is an answer.", ""),
    ("session", "Session", "dimension", "Campaign history", ["problem", "match"], ["LOG"], "approved",
     "The session a problem happened in.", "", "GM foreshadowing has no session."),
    ("encounter", "Encounter", "dimension", "Campaign history", ["problem", "match"], ["LOG"], "approved",
     "The fight or scene, from the GM's recap.", "", ""),
    ("tag", "Problem", "dimension", "Campaign history", ["problem", "match"], ["LOG", "AI"], "approved",
     "What went wrong, as one of 15 tags (fell, got surprised, ran out of healing...).", "Pair with Session as a heat grid.",
     "Tags were drafted from recaps; the GM approved the tag list."),
    ("place", "Place", "dimension", "Campaign history", ["problem"], ["LOG"], "approved", "Where it happened.", "", ""),
    ("foe_type", "Foe type", "dimension", "Campaign history", ["problem"], ["SRD", "LOG"], "approved",
     "Creature type of the main foe, from its SRD stat block.", "", ""),
    ("scope", "Knowledge scope", "dimension", "Knowledge", ["problem"], ["GM"], "approved",
     "Who may know this row: party, one character, or GM only.", "Players never see GM rows; the filter runs before ranking.", ""),
    ("status", "Claim status", "dimension", "Knowledge", ["problem"], ["LOG"], "approved",
     "Canon, rumour, disproved or house rule.", "", "A rumour isn't canon until the GM confirms it."),
    ("approval", "Link approval", "dimension", "Knowledge", ["match"], ["AI", "GM"], "approved",
     "Whether the option-to-problem link was approved by the GM or is still an AI proposal.", "", "Proposed links count, drawn dashed."),
    ("problems", "Problems hit", "measure", "Campaign history", "problem", ["LOG"], "approved",
     "How many problems the party hit.", "", ""),
    ("hp_lost", "HP lost", "measure", "Campaign history", "problem", ["LOG"], "approved",
     "Hit points Tamsin lost to the problem, from the GM's recap.", "", ""),
    ("options", "Options", "measure", "Level-up options", "option", ["SRD"], "approved", "How many options.", "", ""),
    ("helped", "Would have helped", "measure", "Level-up options", "match", ["AI", "LOG"], "approved",
     "Canon problems you could see that this option would have answered, through an approved or proposed link.",
     "Use with New coverage.", "Rumours and other characters' rows never count."),
    ("new_cov", "New coverage", "measure", "Level-up options", "match", ["AI", "LOG"], "approved",
     "Of those, how many nothing you already have answers (through an approved link).", "Sort by this first.", ""),
    ("last", "Last relevant", "measure", "Level-up options", "match", ["LOG"], "approved",
     "The latest session in which it would have helped.", "", "A maximum, so it doesn't add up."),
    ("f_canon", "Canon only", "filter", "Filters", ["problem", "match"], ["LOG"], "approved",
     "Leaves out rumours and disproved claims.", "On by default; Would have helped needs it.", ""),
    ("f_feat", "Feats only", "filter", "Filters", ["option", "match"], ["SRD"], "approved", "Pick type = feat.", "", ""),
    ("f_spell", "Spellbook spells only", "filter", "Filters", ["option", "match"], ["SRD"], "approved", "Pick type = spellbook spell (level 1+).", "", ""),
    ("f_cantrip", "Cantrips only", "filter", "Filters", ["option", "match"], ["SRD"], "approved", "Pick type = cantrip.", "", ""),
    ("f_eligible", "Eligible only", "filter", "Filters", ["option", "match"], ["SRD", "SHEET"], "approved", "Passes its SRD prerequisites at level 4.", "", ""),
    ("f_unknown", "Not already known", "filter", "Filters", ["option", "match"], ["SHEET"], "approved", "Leaves out spells already in your book or cantrips you know.", "", ""),
]
PAIRINGS = [("helped", "needs", "f_canon", "a rumour must not count as something that happened"),
            ("new_cov", "needs", "f_canon", "a rumour must not count as something that happened"),
            ("helped", "use_with", "new_cov", "an option that only repeats what you have is a weaker pick"),
            ("last", "avoid_with", "kind", "the latest session isn't additive across pick types")]


def sheet():
    return {a: v for a, v, _ in SHEET}


def option_id(key, sub=None):
    return "feat:" + key + (":" + sub if sub else "")


# ------------------------------------------------------------------ 2. the knowledge-scope filter (runs first)

def visible(viewer=VIEWER, include_rumours=False):
    """Problems the viewer may see. 'gm' sees everything. A player sees party rows and rows scoped to them.
    Rumours are returned only when asked for, and the caller must keep them out of scores."""
    out = []
    for p in PROBLEMS:
        pid, enc, tag, detail, scope, status, teller, hp = p
        if viewer != "gm" and scope not in ("party", viewer):
            continue
        if status == "rumour" and not include_rumours:
            continue
        out.append(p)
    return out


# ------------------------------------------------------------------ 3. eligibility from SRD rows

def eligible_feat(key, sub, new_level=NEW_LEVEL, sh=None):
    """(ok, reasons). Reasons quote the SRD prerequisite or the sheet row that settles it."""
    sh = sh or sheet()
    f = FEAT.get(key)
    if not f:
        return False, ["not recorded: no SRD 5.2.1 row for '%s'" % key]
    why, ok = [], True
    for pre in f["prerequisites"]:
        if pre.startswith("level.total"):
            need = int(pre.split(">=")[1])
            if new_level < need:
                ok = False; why.append("needs level %d+ (you'd be %d)" % (need, new_level))
        elif "abilities.str" in pre:
            if sh["str"] < 13 and sh["dex"] < 13:
                ok = False; why.append("needs Strength or Dexterity 13+ (Str %d, Dex %d)" % (sh["str"], sh["dex"]))
        elif "fightingStyle" in pre:
            if sh.get("fighting_style", "none") == "none":
                ok = False; why.append("needs the Fighting Style feature (wizards don't get it)")
        else:
            ok = False; why.append("prerequisite not understood: %s (held, not guessed)" % pre)
    if key == "magic-initiate" and sub and ("magic-initiate:" + sub) in [v for a, v, _ in SHEET if a == "feat"]:
        ok = False; why.append("already taken from the Sage background; Repeatable only with a different spell list")
    if key == "ability-score-improvement" and sub:
        for part in sub.split("/"):
            ab, n = part.split("+")
            if sh[ab] + int(n) > 20:
                ok = False; why.append("%s would pass 20" % ab.capitalize())
    if ok and not why:
        why.append("meets every SRD prerequisite" if f["prerequisites"] else "no prerequisite (%s feat)" % f["category"])
    return ok, why


def known_spells():
    return {k for k, _, _ in CANTRIPS} | {k for k, _, _ in SPELLBOOK} | {k for k, _, _ in ALWAYS_PREPARED}


def eligible_spell(key, pick, new_level=NEW_LEVEL):
    """pick: 'cantrip' or 'spellbook'. Wizard list only; spellbook picks must be of a level you have slots for."""
    s = SPELL.get(key)
    if not s:
        return False, ["not recorded: no SRD 5.2.1 row for '%s'" % key]
    if "wizard" not in s["classes"]:
        return False, ["not on the Wizard spell list"]
    if key in known_spells():
        return False, ["already known"]
    if pick == "cantrip":
        return (s["level"] == 0, ["a Wizard cantrip"] if s["level"] == 0 else ["not a cantrip"])
    top = max(SLOTS_BY_LEVEL[new_level])
    if s["level"] == 0:
        return False, ["a cantrip; spellbook picks are level 1+"]
    if s["level"] > top:
        return False, ["level %d; you have slots up to level %d" % (s["level"], top)]
    return True, ["level %d Wizard spell; you have level %d slots" % (s["level"], top)]


# ------------------------------------------------------------------ 4. would it have helped?

def covered_tags():
    """Tags something Tamsin already has addresses (spells known, feats held), through approved links only."""
    have = known_spells() | {"feat:" + v for a, v, _ in SHEET if a == "feat"}
    return {t for o, t, ap, *_ in LINKS if o in have and ap == "approved"}


def rank(options, viewer=VIEWER, include_rumours=False):
    """For each option id: the visible canon problems it would have helped with, and how many of those nothing in
    hand already covers ('new'). Rumours, when included, are listed but never counted."""
    vis = visible(viewer, include_rumours)
    cov = covered_tags()
    out = []
    for oid in options:
        hits, rumours = [], []
        for o, tag, ap, by, why in LINKS:
            if o != oid:
                continue
            for p in vis:
                if p[2] != tag:
                    continue
                (rumours if p[5] == "rumour" else hits).append({"problem": p[0], "tag": tag, "approval": ap, "session": _session(p[1]), "covered": tag in cov})
        new = [h for h in hits if not h["covered"]]
        last = max([h["session"] or 0 for h in hits], default=0)
        appr = sum(1 for h in hits if h["approval"] == "approved")
        out.append({"option": oid, "helped": len(hits), "new": len(new), "approved": appr, "last": last, "hits": hits, "rumours": rumours})
    out.sort(key=lambda r: (-r["new"], -r["helped"], -r["approved"], -r["last"], r["option"]))
    return out


def _session(enc):
    return next((e[1] for e in ENCOUNTERS if e[0] == enc), None)


# ------------------------------------------------------------------ 5. the gate

def gate(proposal, viewer=VIEWER):
    """proposal: {feat: (key, sub), spellbook: [k, k], cantrip: k, evidence: [problem ids]}. Returns the check list;
    the proposal may go to the GM's desk only if every check passes. Stops at the first failure (pilot rule)."""
    checks = []

    def check(name, ok, detail):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        return ok

    sb, ct, ft = proposal.get("spellbook", []), proposal.get("cantrip"), proposal.get("feat")
    if not check("G1 counts", len(sb) == 2 and len(set(sb)) == 2 and ct and ft,
                 "level 4 gives 1 feat, 2 spellbook spells and 1 cantrip; got %d spell(s), %s cantrip, %s feat"
                 % (len(set(sb)), "1" if ct else "no", "1" if ft else "no")):
        return checks
    srd_ok = ft[0] in FEAT and all(k in SPELL for k in sb + [ct])
    missing = [k for k in [ft[0]] + sb + [ct] if k not in FEAT and k not in SPELL]
    if not check("G2 source", srd_ok, "every pick is an SRD 5.2.1 row" if srd_ok else "not recorded in the store: %s (only SRD rows, or a house row the GM approved)" % ", ".join(missing)):
        return checks
    fok, fwhy = eligible_feat(*ft)
    if not check("G3 feat prerequisites", fok, "; ".join(fwhy)):
        return checks
    bad = [(k, eligible_spell(k, "spellbook")[1][0]) for k in sb if not eligible_spell(k, "spellbook")[0]]
    cok, cwhy = eligible_spell(ct, "cantrip")
    if not check("G4 spell eligibility", not bad and cok,
                 "all on the Wizard list, at a level you have slots for, not already known" if not bad and cok
                 else "; ".join("%s: %s" % b for b in bad) + ("" if cok else "; %s: %s" % (ct, cwhy[0]))):
        return checks
    vis = {p[0] for p in visible(viewer)}
    leak = [e for e in proposal.get("evidence", []) if e not in vis]
    if not check("G5 knowledge scope", not leak, "every cited row is visible to %s" % PARTY.get(viewer, {"name": viewer})["name"] if not leak
                 else "cites rows outside the viewer's scope (not shown): %d" % len(leak)):
        return checks
    check("G6 no overwrite", True, "level-3 rows stay; level-4 rows are added beside them with session 10 as their date")
    return checks


def apply(proposal, decided_by="GM", session=10):
    """An approved proposal as new rows. The caller keeps the old rows; this returns only the additions."""
    sh = sheet()
    rows = [("level", NEW_LEVEL), ("feat", option_id(*proposal["feat"])[5:])]
    k, sub = proposal["feat"]
    if k == "ability-score-improvement":
        for part in sub.split("/"):
            ab, n = part.split("+")
            rows.append((ab, sh[ab] + int(n)))
    mod = (dict(rows).get("con", sh["con"]) - 10) // 2
    rows.append(("hp_max", 6 + mod + (NEW_LEVEL - 1) * (4 + mod)))   # SRD fixed HP: 6 + Con at level 1, then 4 + Con
    rows += [("spellbook", s) for s in proposal["spellbook"]] + [("cantrip", proposal["cantrip"])]
    return [{"entity": "char:tamsin", "attr": a, "value": v, "session": session, "approval": "approved",
             "origin": "typed", "decided_by": decided_by} for a, v in rows]


# ------------------------------------------------------------------ 1. the store as rows, and the Studio payload

def rows():
    out = []
    add = lambda e, a, v, src, origin="typed", ap="approved", s=None, scope="party", status="canon": out.append(
        {"entity": e, "attr": a, "value": v, "source": src, "origin": origin, "approval": ap, "session": s, "scope": scope, "status": status})
    for a, v, s in SHEET:
        add("char:tamsin", a, v, "character sheet", s=s, scope="tamsin")
    for k, how, s in CANTRIPS:
        add("char:tamsin", "cantrip", k, "character sheet", s=s, scope="tamsin")
    for k, how, s in SPELLBOOK:
        add("char:tamsin", "spellbook", k, "character sheet", s=s, scope="tamsin")
    for n, d, t, r in SESSIONS:
        add("session:%d" % n, "recap", r, "GM recap", s=n)
    for e in ENCOUNTERS:
        add("enc:" + e[0], "title", e[2], "GM recap", s=e[1])
    for p in PROBLEMS:
        add("problem:" + p[0], "tag", p[2], p[6], s=_session(p[1]), scope=p[4], status=p[5])
    for c in CLAIMS:
        add("claim:" + c[0], "text", c[2], c[4], s=c[1], scope=c[5], status=c[3])
    for o, t, ap, by, why in LINKS:
        add("link:%s>%s" % (o, t), "helps_with", t, by, origin="typed" if ap == "approved" else "inferred", ap=ap)
    for o, t, why in REJECTED:
        add("link:%s>%s" % (o, t), "review", "rejected", why, origin="inferred", ap="proposed")
    return out


def payload():
    feats = []
    for key, sub, label in FEAT_OPTIONS:
        ok, why = eligible_feat(key, sub)
        feats.append({"id": option_id(key, sub), "key": key, "sub": sub, "label": label, "eligible": ok, "why": why,
                      "category": FEAT[key]["category"]})
    spells = []
    for s in SRD["spells"]:
        if "wizard" not in s["classes"]:
            continue
        pick = "cantrip" if s["level"] == 0 else "spellbook"
        ok, why = eligible_spell(s["key"], pick)
        spells.append({"id": s["key"], "pick": pick, "eligible": ok, "why": why})
    expected = {"player": rank([o["id"] for o in feats if o["eligible"]] + [s["id"] for s in spells if s["eligible"]])[:8],
                "gm": rank([o["id"] for o in feats if o["eligible"]] + [s["id"] for s in spells if s["eligible"]], viewer="gm")[:8]}
    good = {"feat": ("alert", None), "spellbook": ["shatter", "see-invisibility"], "cantrip": "ray-of-frost", "evidence": ["p4", "p6"]}
    return {
        "campaign": CAMPAIGN, "viewer": VIEWER, "new_level": NEW_LEVEL, "party": PARTY,
        "sheet": [{"attr": a, "value": v, "session": s} for a, v, s in SHEET],
        "cantrips": [{"key": k, "how": h, "session": s} for k, h, s in CANTRIPS],
        "spellbook": [{"key": k, "how": h, "session": s} for k, h, s in SPELLBOOK],
        "always_prepared": [{"key": k, "how": h, "session": s} for k, h, s in ALWAYS_PREPARED],
        "slots": SLOTS_BY_LEVEL, "cantrips_by_level": CANTRIPS_BY_LEVEL, "prepared_by_level": PREPARED_BY_LEVEL,
        "sessions": [{"n": n, "date": d, "title": t, "recap": r} for n, d, t, r in SESSIONS],
        "encounters": [{"id": e[0], "session": e[1], "title": e[2], "place": e[3], "foes": e[4], "outcome": e[5], "rounds": e[6], "hp_low": e[7]} for e in ENCOUNTERS],
        "tags": TAGS,
        "problems": [{"id": p[0], "enc": p[1], "tag": p[2], "detail": p[3], "scope": p[4], "status": p[5], "teller": p[6], "hp": p[7], "session": _session(p[1])} for p in PROBLEMS],
        "claims": [{"id": c[0], "session": c[1], "text": c[2], "status": c[3], "teller": c[4], "scope": c[5]} for c in CLAIMS],
        "loot": [{"id": l[0], "session": l[1], "item": l[2], "holder": l[3], "note": l[4]} for l in LOOT],
        "links": [{"option": o, "tag": t, "approval": ap, "by": by, "why": why} for o, t, ap, by, why in LINKS],
        "rejected": [{"option": o, "tag": t, "why": w} for o, t, w in REJECTED],
        "feat_options": feats, "spell_options": spells,
        "sem_fields": [dict(zip(("id", "name", "role", "folder", "facts", "source", "approval", "definition", "how", "caveat"), f)) for f in SEM_FIELDS],
        "pairings": [{"from": a, "kind": k, "to": b, "reason": r} for a, k, b, r in PAIRINGS],
        "srd": SRD, "rows": rows(), "expected_rank": expected,
        "sample_gate": {"good": gate(good), "apply": apply(good)},
    }


if __name__ == "__main__":
    json.dump(payload(), sys.stdout, ensure_ascii=False, separators=(",", ":"))
