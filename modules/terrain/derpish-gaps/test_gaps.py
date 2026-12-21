"""Checks for the Derpish gap speedrun: the sealed rows still match their seal, and replies split as expected."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gaps  # noqa: E402


def test_seal_holds():
    gaps.check_seal()


def test_every_element_has_a_node_and_category():
    nodes = {r["node"] for r in gaps.rows("tree.csv")}
    cats = {r["cat"] for r in gaps.rows("categories.csv")}
    for e in gaps.rows("elements.csv"):
        assert e["node"] in nodes and e["cat"] in cats and e["predict"] in ("K", "L"), e


def test_split_reply():
    s, m, o = gaps.split_reply("1. count(#1)\nmissing: who does it\nhello")
    assert s == ["1. count(#1)"] and m == ["who does it"] and o == ["hello"]


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
    print("OK")
