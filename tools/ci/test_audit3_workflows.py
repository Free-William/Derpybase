# SPDX-License-Identifier: Apache-2.0
"""Workflow hygiene (AG-P1-15g, audit3). Run: python tools/ci/test_audit3_workflows.py

- every workflow says what its token may do (a top-level permissions: block), so none inherits the repo default;
- github.base_ref / head_ref never sit inside a run: script (a branch name is text an attacker picks): they come in
  through env: and the script reads "$BASE_REF";
- an append-only check never falls back to an empty baseline when the base branch itself is missing: only a file
  that isn't on the base yet starts empty.
"""
import re
import unittest
from pathlib import Path

WF = Path(__file__).resolve().parents[2] / ".github" / "workflows"


BLOCK_SCALAR = re.compile(r"^[|>](?:[+-]?\d*|\d*[+-]?)$")
UNTRUSTED_EXPR = re.compile(
    r"\$\{\{\s*github\.(?:base_ref|head_ref|event\.(?:pull_request\.(?:title|body|head\.(?:ref|label))|"
    r"issue\.(?:title|body)|comment\.body|review\.body|review_comment\.body|commits\[[^\]]*\]\.message|"
    r"head_commit\.message|discussion\.(?:title|body)))"
)


def runs(text):
    """The text of every run: block (single line or any YAML block scalar |, >, |-, >-, |+, >+, |2, etc.)."""
    out, lines = [], text.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"^(\s*)(?:- )?run:\s*(.*)$", line)
        if not m:
            continue
        rhs = m.group(2).strip()
        if not BLOCK_SCALAR.fullmatch(rhs):
            out.append(rhs)
            continue
        ind = len(m.group(1))
        body = []
        for nxt in lines[i + 1:]:
            if nxt.strip() and len(nxt) - len(nxt.lstrip()) <= ind:
                break
            body.append(nxt)
        out.append("\n".join(body))
    return out


class Workflows(unittest.TestCase):
    def files(self):
        fs = sorted(WF.glob("*.yml"))
        self.assertGreater(len(fs), 10)
        return fs

    def test_every_workflow_says_what_its_token_may_do(self):
        missing = [f.name for f in self.files() if not re.search(r"^permissions:", f.read_text("utf-8"), re.M)]
        self.assertEqual(missing, [])
        write_all = [f.name for f in self.files() if re.search(r"^permissions:\s*write-all\b", f.read_text("utf-8"), re.M)]
        self.assertEqual(write_all, [])

    def test_branch_names_never_sit_inside_a_script(self):
        bad = [(f.name, r.strip()[:80]) for f in self.files() for r in runs(f.read_text("utf-8"))
               if UNTRUSTED_EXPR.search(r)]
        self.assertEqual(bad, [])

    def test_append_only_checks_never_compare_against_nothing(self):
        for name in ("forks.yml", "history.yml", "process-log.yml"):
            text = (WF / name).read_text("utf-8")
            self.assertIn("BASE_REF: ${{ github.base_ref }}", text, name)
            script = [r for r in runs(text) if "append-only" in r]
            self.assertTrue(script, name)
            self.assertIn('git rev-parse --verify --quiet "origin/$BASE_REF"', script[0], name)
            self.assertNotIn("2>/dev/null ||", script[0], name)


if __name__ == "__main__":
    unittest.main()
