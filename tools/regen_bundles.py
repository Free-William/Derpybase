"""Refresh DERPYBASE-ALL-IN-ONE.md, DERPYBASE-ESSENTIALS.md and PUBLISHED-FILES.sha256 from the working tree.

Run from the repository root after any change to a file the bundles embed:   python3 tools/regen_bundles.py
Each bundle embeds files verbatim under `<!-- FILE: path -->` headings; every embedded copy is replaced by the
current file, its digest in the bundle's Sources list is updated, and the manifest is rewritten last
(every tracked file except itself, sorted bytewise, "sha256 *path"). Which files a bundle holds is decided by the
bundle itself: to add one, add its heading and a Sources line by hand, then run this.
"""
import hashlib, re, subprocess, datetime
from manifest_inputs import tracked_files, BUNDLE_END
from pathlib import Path
import argparse

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--check", action="store_true")
check = parser.parse_args().check
outputs = {}

files = tracked_files(".")
head = subprocess.run(['git','rev-parse','--short','HEAD'],capture_output=True,text=True).stdout.strip()
now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
if not head:
    raise SystemExit("a committed HEAD is required")


def read_source(name):
    path = Path(name)
    if name not in files or not path.resolve().is_relative_to(Path.cwd()):
        raise ValueError("invalid bundle source: " + name)
    return path.read_bytes()


for bundle in ['DERPYBASE-ALL-IN-ONE.md','DERPYBASE-ESSENTIALS.md']:
    text = open(bundle,encoding='utf-8').read()
    out=[]; pos=0
    for m in re.finditer(r'^<!-- FILE: (.+?) -->\n\n## File: `\1`\n\n', text, re.M):
        if m.start() < pos: continue
        p=m.group(1); b=m.end()
        e = b + re.search(BUNDLE_END, text[b:]).start()
        if e == len(text):
            e = len(text.rstrip("\n"))
        new = read_source(p).decode("utf-8").replace("\r\n", "\n").rstrip("\n")
        out.append(text[pos:b]); out.append(new); pos=e
    out.append(text[pos:]); text=''.join(out)
    def fix(m):
        p=m.group(2)
        return hashlib.sha256(read_source(p)).hexdigest()+'  '+p
    i=text.index('## Sources'); j=text.index('```', text.index('```',i)+3)
    seg=re.sub(r'^([0-9a-f]{64})  (.+)$', fix, text[i:j], flags=re.M)
    text=text[:i]+seg+text[j:]
    if not check:
        text = re.sub(r'Generated \S+ from commit `[0-9a-f]+`', f'Generated {now} from commit `{head}`', text, count=1)
    outputs[bundle] = text.encode("utf-8")

outputs["PUBLISHED-FILES.sha256"] = "".join(
    hashlib.sha256(outputs[f] if f in outputs else Path(f).read_bytes()).hexdigest() + " *" + f + "\n"
    for f in files).encode("utf-8")
for name, data in outputs.items():
    if check:
        if not Path(name).exists() or Path(name).read_bytes() != data:
            raise SystemExit("stale: " + name)
    else:
        Path(name).write_bytes(data)
    print(name, len(data))
