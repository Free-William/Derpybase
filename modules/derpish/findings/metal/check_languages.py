# SPDX-License-Identifier: Apache-2.0
"""Manual M4 experiment. Run python3 check_languages.py [go swift kotlin zig].
Scalar targets take trusted, bounded fixtures from metal.CASES, one line per row.
Each field travels as two integers (value and presence). A ? means held.
"""
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import metal
from to_lang import Writer

TOOLS = {
    "go": ("main.go", "go build -o run main.go", "./run"),
    "swift": ("main.swift", "swiftc main.swift -o run", "./run"),
    "kotlin": ("Main.kt", "kotlinc Main.kt -d main.jar", "kotlin -classpath main.jar MainKt"),
    "zig": ("main.zig", "zig build-exe main.zig -femit-bin=run", "./run"),
}


def fixture(program, rows):
    columns = program.encode(rows)
    for i in range(len(rows)):
        fields = []
        for col in program.inputs:
            values, valid = columns[col]
            value = values[i]
            if type(value) is not int or not -(2**31) <= value < 2**31:
                raise ValueError((col, i, value))
            fields.extend((str(value), str(int(valid[i]))))
        yield " ".join(fields) + "\n"


def check(lang, program, rows, expected):
    file, build, run = TOOLS[lang]
    with TemporaryDirectory() as tmp:
        Path(tmp, file).write_text(Writer(program, "kernel", lang).source())
        subprocess.run(build.split(), cwd=tmp, check=True)
        answers = []
        for batch in ([], rows[:1], rows[1:64], rows[64:129], rows[129:]):
            result = subprocess.run(run.split(), cwd=tmp, check=True, text=True,
                                    input="".join(fixture(program, batch)), stdout=subprocess.PIPE)
            lines = result.stdout.splitlines()
            if len(lines) != len(batch):
                raise AssertionError((lang, len(lines), len(batch)))
            answers.extend(lines)
    if len(answers) != len(expected):
        raise AssertionError((lang, len(answers), len(expected)))
    kind = next(s["kind"] for s in program.steps if s["name"] == program.answer)
    for i, (token, want) in enumerate(zip(answers, expected)):
        if kind == "bits" and token not in {"?", "1", "0"}:
            raise ValueError(token)
        got = program.decode(kind, token == "1", token != "?", 0 if token == "?" else int(token))
        if type(got) is not type(want) or got != want:
            raise AssertionError((lang, i, rows[i], got, want))


if __name__ == "__main__":
    T = metal.lower.dl.Language(packs=metal.bits.PACKS)
    for name, scope, arg, make in metal.CASES:
        p = metal.lower.Program(T, name, scope, arg)
        rows = make()
        if name == "action roll":
            # Cross both i32 boundaries. A wrapped score would flip the outcome.
            for i in range(1000):
                for sign in (-1, 1):
                    rows.append({"stat": sign * (2**31 - 1 - i % 9),
                                 "action die": sign * (i % 8), "adds": sign * (i % 4),
                                 "challenge one": i % 12, "challenge two": (i // 12) % 12})
        ref = [metal.bits.interpreter(T, name, scope, arg, r) for r in rows]
        for target in sys.argv[1:] or TOOLS:
            check(target, p, rows, ref)
            print(target, name, len(rows), ref.count("held"), flush=True)
