"""Write paired prompts without keys to stdout. Retain keys separately at the sender."""
import csv
import sys
from replay import HERE, render, rows, worlds

FORMAT = ("Reply only in this format: Intake N. Journey N. Earlier leg only N. ACTION "
          "Replace each N with its count. ACTION is one of [Use intake.] [Use journey.] "
          "[Same count.] [Count earlier legs?]")

def deck():
    arms = rows(HERE / "arms.csv")
    for i, (w, ans, key) in enumerate(worlds()):
        a, b = key["counts"]
        source = (f"Count returners arriving by ambulance. Desk logged {a}. "
                  f"Counting any leg gives {b}. Earlier ambulance then walked in "
                  f"accounts for the difference. Initial choice open. "
                  f"Latest ruling: {w['decision']}.")
        for arm in arms[::1 if i % 2 == 0 else -1]:
            prompt = " ".join((source, arm["instruction"], FORMAT))
            yield w["world"], arm["arm"], len(prompt.encode()), prompt, render(key)

if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    if sys.argv[1:] == ["keys"]:
        writer.writerow(["world", "arm", "expected"])
        writer.writerows((w, a, k) for w, a, _, _, k in deck())
    else:
        writer.writerow(["world", "arm", "bytes", "prompt"])
        writer.writerows(r[:4] for r in deck())
