# SPDX-License-Identifier: Apache-2.0
"""M6. A deliberately small, straight-line VM for the existing bits.py format."""
import sys
from copy import copy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import bits  # noqa: E402

KEY = ("is a fair roll", "games/ironsworn/workshop")
COLUMNS = ("action die", "challenge one", "challenge two")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify(language, payload, declared):
    """Trusted language and column contract. Return immutable, typed instructions.
    No late lookup of programs, expressions, names or column addresses in the VM.
    """
    require(type(payload) is bytes and 0 < len(payload) <= 4096, "byte budget")
    try:
        steps = bits.unpack_program(language, KEY, payload)
        # unpack alone loses tag and framing information. Require canonical bytes.
        shadow = copy(language)
        shadow.steps = {KEY: steps}
        canonical = bits.pack_program(shadow, KEY)
    except (IndexError, KeyError, ValueError, OverflowError) as exc:
        raise ValueError("invalid encoding") from exc
    require(payload == canonical, "noncanonical encoding")
    require(0 < len(steps) <= 64, "step budget")
    types, plan = {}, []
    for step in steps:
        name, op = step["name"], step["word"]
        args = step["args"].split("|")
        require(name and name != "roll" and bits.dl.arg_kind(name) == "name"
                and name not in types, "ambiguous destination")
        require(not language.program(op, KEY[1]), "program call")
        if op == "field":
            require(len(args) == 2 and args[0] == "roll"
                    and bits.dl.arg_kind(args[1]) == "text", "literal field required")
            col = args[1][1:-1]
            require(col in declared, "undeclared column")
            operands, kind = (col,), "number"
        else:
            require(op in ("at least", "either"), "unsupported word")
            kind = "bit"
            want, count = ("number", 2) if op == "at least" else ("bit", 3)
            require(len(args) == count, "arity")
            operands = []
            for a in args:
                if want == "number" and bits.dl.arg_kind(a) == "number":
                    require(-32768 <= int(a) <= 32767, "literal range")
                    operands.append(int(a))
                else:
                    require(types.get(a) == want, "expected earlier " + want)
                    operands.append(a)
        types[name] = kind
        plan.append((name, op, tuple(operands)))
    require(types.get("answer") == "bit", "missing answer")
    return tuple(plan)


def checked_number(value):
    require(value is None or type(value) is int and -32768 <= value <= 32767,
            "expected signed 16-bit integer or missing")
    return value


def scalar(plan, row):
    """Run verify's output on plain data. None carries a held result internally."""
    env = {}
    for name, op, args in plan:
        if op == "field":
            result = checked_number(row.get(args[0]))
        elif op == "at least":
            a, b = (env.get(x, x) for x in args)
            result = None if a is None or b is None else a >= b
        else:
            test, yes, no = map(env.get, args)
            result = None if test is None else yes if test else no
        env[name] = result
    return "held" if env["answer"] is None else env["answer"]
