# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The LoRA kit's data handling, without torch or a model: a stand-in tokenizer (one token a character).

audit3 (2026-12-26): CX-03, the right-slice could drop every target token at the length limit and train on nothing
(nan loss); CW-P1-4, cut completions were silent; AG-P0-3, kin.py sft's chat examples must train; AG-P1-02, the eval
read only the first line, gave up after 96 tokens and left failed replies out of the denominators.

    python -m unittest modules/savant/lora/test_lora_kit.py
"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(os.path.dirname(HERE)), "pocket-kin")]
import eval_lora  # noqa: E402
import train_lora  # noqa: E402


class CharTok:
    """One token a character; EOS is 0. With a template when asked, like an Instruct model's tokenizer."""
    eos_token_id = 0

    def __init__(self, template=False):
        self.chat_template = "{{ messages }}" if template else None

    def __call__(self, text, add_special_tokens=False):
        return {"input_ids": [ord(c) for c in text]}

    def apply_chat_template(self, messages, add_generation_prompt=True, tokenize=False, enable_thinking=None):
        self.thinking = enable_thinking
        return "".join("<%s>%s" % (m["role"], m["content"]) for m in messages) + "<assistant>"


class Encode(unittest.TestCase):
    def test_the_three_boundaries(self):
        tok, ab = CharTok(), {"completion": "ab"}   # 2 target tokens + EOS
        fits, stats = train_lora.encode_all(tok, [dict(ab, prompt="p" * 7)], 10)
        self.assertEqual(sum(l != -100 for l in fits[0][1]), 3)
        self.assertEqual((stats["truncated_completions"], stats["zero_label"]), (0, 0))
        # cut short (audit 3 round 2): its EOS, or EOS and part of the answer, is lost, so it isn't trained on
        for n in (8, 9):
            cut, stats = train_lora.encode_all(tok, [dict(ab, prompt="p" * 7), dict(ab, prompt="p" * n)], 10)
            self.assertEqual(len(cut), 1, n)
            self.assertEqual((stats["used"], stats["truncated_completions"], stats["zero_label"]), (1, 1, 0), n)
            self.assertTrue(all(l[-1] == tok.eos_token_id for _, l in cut))   # every trained target ends in EOS
        none, stats = train_lora.encode_all(tok, [dict(ab, prompt="p" * 7), dict(ab, prompt="p" * 10)], 10)
        self.assertEqual(len(none), 1)                  # the example with no target left is not trained on
        self.assertEqual((stats["examples"], stats["used"], stats["zero_label"]), (2, 1, 1))
        self.assertEqual(stats["supervised_tokens"], 3)

    def test_empty_prompt_counts_only_targets_after_the_causal_shift(self):
        with self.assertRaises(SystemExit):
            train_lora.encode_all(CharTok(), [{"prompt": "", "completion": ""}], 10)
        _, stats = train_lora.encode_all(CharTok(), [{"prompt": "", "completion": "a"}], 10)
        self.assertEqual(stats["supervised_tokens"], 1)

    def test_nothing_to_learn_refuses_to_start(self):
        with self.assertRaises(SystemExit) as e:
            train_lora.encode_all(CharTok(), [{"prompt": "p" * 12, "completion": "ab"}], 10)
        self.assertIn("no target token", str(e.exception))

    def test_prompt_completion_pairs_wear_the_chat_template_when_the_model_has_one(self):
        tok = CharTok(template=True)
        data, stats = train_lora.encode_all(tok, [{"prompt": "Caption this.", "completion": "{}"}], 100)
        text = "".join(chr(i) for i in data[0][0] if i)
        self.assertTrue(text.startswith("<user>Caption this.<assistant>"))
        self.assertIs(tok.thinking, False)
        self.assertTrue(stats["template"])
        self.assertEqual(eval_lora.prompt_text(tok, "Caption this.", True), "<user>Caption this.<assistant>")
        self.assertEqual(eval_lora.prompt_text(tok, "Caption this.", False), "Caption this.")

    def test_kin_sft_chat_examples_train(self):
        import kin
        pairs = [json.loads(json.dumps(r)) for r in kin.sft("patch-pocket")]
        data, stats = train_lora.encode_all(CharTok(), pairs, 4096)
        self.assertEqual(stats["used"], len(pairs))
        self.assertTrue(all(any(l != -100 for l in lab) for _, lab in data))
        last = pairs[1]["messages"][-1]["content"]
        self.assertEqual("".join(chr(l) for l in data[1][1] if l not in (-100, 0)), last)   # loss on the reply only


class Eval(unittest.TestCase):
    TRUTH = {"caption": "Paid amount", "description": "Dollars paid. Never add it up.", "summarize": "avg"}

    def test_json_is_found_fenced_or_pretty_printed(self):
        pretty = '```json\n{\n  "caption": "Paid amount",\n  "description": "Dollars paid. Do not add."\n}\n```'
        s = eval_lora.checks(pretty, self.TRUTH)
        self.assertEqual((s["json"], s["caption exact"], s["unit"], s["no_add"]), (1, 1, 1, 1))

    def test_a_failed_reply_stays_in_every_denominator(self):
        rows = [eval_lora.checks('{"caption": "Paid amount", "description": "Dollars paid. Do not add."}', self.TRUTH),
                eval_lora.checks("I think the caption is", self.TRUTH)]
        tot = eval_lora.totals(rows)
        for k in ("json", "caption exact", "unit", "no_add", "short"):
            self.assertEqual(tot[k], (1, 2), k)

    def test_thinking_is_not_the_answer(self):
        s = eval_lora.checks('<think>{"caption": "x"}</think>{"caption": "Paid amount", "description": "Dollars."}', self.TRUTH)
        self.assertEqual(s["caption exact"], 1)

    def test_the_generation_cap_is_room_for_a_whole_answer(self):
        self.assertGreaterEqual(eval_lora.MAX_NEW, 256)


if __name__ == "__main__":
    unittest.main()
