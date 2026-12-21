import csv, sys, importlib.util, os
d = "/tmp/db/modules/terrain/derpish-gaps/runs/f2/a"
out = os.path.join(d, "forward.csv")
rows = []
for name in ["chunk1.py", "chunk2.py"]:
    spec = importlib.util.spec_from_file_location(name, os.path.join(d, name))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    rows += m.ROWS
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["model", "node", "reply"])
    for node, reply in rows:
        w.writerow(["claude-haiku-a", node, reply])
print(len(rows))
