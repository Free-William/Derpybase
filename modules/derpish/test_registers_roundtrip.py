"""C72 register, voice, skin, and Most Derpish full-vocabulary round-trip checks."""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import derpish as dl  # noqa: E402


SLOT_BANKS = [
    {"thing": "item", "name": '"col"', "text": '"abc"', "form": '"iso"', "day": "d1", "month": "m1",
     "number": "5", "list": "xs", "program": "pred", "groups": "gs", "yes or no": "flag"},
    {"thing": "other", "name": '"col2"', "text": '"xyz"', "form": '"us"', "day": "d2", "month": "m2",
     "number": "10", "list": "ys", "program": "pred2", "groups": "gs2", "yes or no": "flag2"},
    {"thing": "third", "name": '"col3"', "text": '"note"', "form": '"uk"', "day": "d3", "month": "m3",
     "number": "2", "list": "zs", "program": "pred3", "groups": "gs3", "yes or no": "flag3"},
    {"thing": "fourth", "name": '"col4"', "text": '"extra"', "form": '"eu"', "day": "d4", "month": "m4",
     "number": "-240", "list": "ws", "program": "pred4", "groups": "gs4", "yes or no": "flag4"},
]


def _render_word(T, word, voice, step_name="ans", args=None, ctx=None):
    takes = T.words[word]["takes"].split("|")
    if args is None:
        args = [SLOT_BANKS[min(i, 3)].get(sl, "arg%d" % (i + 1)) for i, sl in enumerate(takes)]
    slots, says = dl.voice_says(T, word, "", voice)
    rendered = []
    for a, sl in zip(args, slots):
        if ctx and a.startswith("@"):
            rendered.append("*%s* " % a[1:] + dl.mark(T, voice, "@here").replace("{v}", ctx[a[1:]]))
        else:
            rendered.append(dl.render_arg(T, None, "", a, sl, voice))
    body = dl.fill(says, rendered)
    line = dl.mark(T, voice, "@line").replace("{n}", "1").replace("{name}", step_name).replace("{body}", body)
    return line, args


class TestRegistersRoundTrip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.T = dl.Language()

    def test_01_all_voice_patterns_carry_every_argument_slot(self):
        """Every voice template must reference every {1..k} argument slot of its core word (C72-F02)."""
        missing = []
        for voice in sorted({v for v, _ in self.T.voices}):
            for w, row in sorted(self.T.words.items()):
                takes = row["takes"].split("|")
                says = self.T.voices[(voice, w)]["says"]
                seen = {int(x) for x in re.findall(r"\{(\d)\}", says)}
                want = set(range(1, len(takes) + 1))
                if seen != want:
                    missing.append((voice, w, sorted(seen), sorted(want)))
        self.assertEqual(missing, [], "voice templates missing/extra slots: %s" % missing)

    def test_02_repeated_placeholder_words_round_trip_in_all_voices(self):
        """compare and split at must round-trip with exact arity across plain, little, and butler (C72-F01/F02)."""
        for word in ("compare", "split at"):
            for voice in (None, "little", "butler"):
                line, args = _render_word(self.T, word, voice)
                got = dl.parse_step(self.T, None, "", line, {"ans"} | set(args), voice)
                self.assertEqual(got, [("ans", word, "|".join(args))],
                                 "word=%r voice=%r line=%r -> %r" % (word, voice, line, got))

    def test_03_mismatched_repeated_placeholder_is_rejected(self):
        """Tampered sentence with inconsistent repeated placeholder must parse to [] (C72-F01)."""
        bad_plain = "1. *halves* is *runs* in two piles by *run day*: before *d3*, and from *d4* on."
        bad_butler = "Step 1, *halves*: *runs* sorted into two piles by *run day*: those before *d3*, and those from *d4* on."
        self.assertEqual(dl.parse_step(self.T, None, "", bad_plain, {"halves", "runs", "run day", "d3", "d4"}, None), [])
        self.assertEqual(dl.parse_step(self.T, None, "", bad_butler, {"halves", "runs", "run day", "d3", "d4"}, "butler"), [])

    def test_04_all_core_words_round_trip_across_all_voices_and_skins(self):
        """Every core word must round-trip across plain, little, butler, all skins.csv, and all most.csv (C72-F03/F05)."""
        bad = dl.word_round_trip(self.T, include_most=True)
        self.assertEqual(bad, [], "word_round_trip failures (%d): %s" % (len(bad), bad[:5]))

    def test_05_context_here_payload_is_shielded_during_skin_and_unskin(self):
        """[here: {v}] and [as provided: {v}] payloads must stay untouched by skin, overreg, and unskin (C72-F04)."""
        cases = [
            ("pip", "little", "yes if ready"),
            ("most-kid", "little", "[batch 2] brought people now"),
            ("kaiju", "little", "Big one, check"),
            ("most-kid", "little", "brought people now"),
            ("most-kid-high", "butler", "brought 3 times a day"),
            ("most-kid-high", "butler", "seen gooder days"),
            ("most-kid-high-gentle", "butler", "equals 5, without repeats"),
            ("most-kid-high-fun", "butler", "check this: taken away"),
            ("most-kid-high-gentle-hearth", "butler", "matches exactly 2 times a day"),
        ]
        for sk, voice, payload in cases:
            line, args = _render_word(self.T, "field", voice, args=["row", "@note"], ctx={"note": payload})
            skinned = dl.skin(self.T, sk, [line])[0]
            unskinned = dl.unskin(self.T, sk, [skinned])[0]
            self.assertIn(payload, skinned, "skin %s mutated context payload: %r" % (sk, skinned))
            self.assertEqual(unskinned, line, "unskin %s failed to restore line: %r vs %r" % (sk, unskinned, line))

    def test_06_unknown_skin_fails_closed(self):
        """skin() and unskin() must raise KeyError on unknown skin names rather than passing through (C72-F04)."""
        sample = ["1. *n*: how many in *xs*."]
        with self.assertRaises(KeyError):
            dl.skin(self.T, "no-such-skin", sample)
        with self.assertRaises(KeyError):
            dl.unskin(self.T, "no-such-skin", sample)

    def test_07_t8_catches_missing_slot_and_skin_word_collision(self):
        """check(T, ['T8']) and most_round_trip(T) must catch core-word slot loss and Most collisions (C72-F05)."""
        bent = dl.Language()
        bent.programs = {}
        bent.voices = dict(bent.voices)
        bent.voices[("little", "split at")] = dict(bent.voices[("little", "split at")],
                                                   says="{1} in two piles: before {3}, and after")
        res = dict((cid, (ok, bad)) for cid, ok, bad in dl.check(bent, only=["T8"]))
        self.assertFalse(res["T8"][0], "T8 must fail when a voice template drops an argument slot")

        bent2 = dl.Language()
        bent2.programs = {}
        bent2.voices = dict(bent2.voices)
        bent2.voices[("butler", "up to n tries")] = dict(bent2.voices[("butler", "up to n tries")],
                                                         says="{1} attempted on {2}, retried up to {3} times in all")
        self.assertTrue(dl.most_round_trip(bent2),
                        "most_round_trip must catch butler up to n tries collision with most-kid-high times")


if __name__ == "__main__":
    unittest.main()
