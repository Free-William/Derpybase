"""Refresh DERPYBASE-ALL-IN-ONE.md, DERPYBASE-ESSENTIALS.md and PUBLISHED-FILES.sha256 from the working tree.

Run from the repository root after any change to a file the bundles embed:   python3 tools/regen_bundles.py
Each bundle embeds files verbatim under `<!-- FILE: path -->` headings; every embedded copy is replaced by the
current file, its digest in the bundle's Sources list is updated, and the manifest is rewritten last
(every tracked file except itself, sorted bytewise, "sha256 *path"). Which files a bundle holds is decided by the
bundle itself: to add one, add its heading and a Sources line by hand, then run this.
"""
import hashlib, re, subprocess, datetime, os, sys
head = subprocess.run(['git','rev-parse','--short','HEAD'],capture_output=True,text=True).stdout.strip()
now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
ENDS = ['\n\n\n<!-- FILE: ', '\n\n---\n\n# Part ']
for bundle in ['DERPYBASE-ALL-IN-ONE.md','DERPYBASE-ESSENTIALS.md']:
    text = open(bundle,encoding='utf-8').read()
    out=[]; pos=0
    for m in re.finditer(r'^<!-- FILE: (.+?) -->\n\n## File: `\1`\n\n', text, re.M):
        if m.start() < pos: continue
        p=m.group(1); b=m.end()
        e=min([x for x in (text.find(s,b) for s in ENDS) if x!=-1] or [len(text.rstrip('\n'))])
        new=open(p,encoding='utf-8').read().rstrip('\n')
        out.append(text[pos:b]); out.append(new); pos=e
    out.append(text[pos:]); text=''.join(out)
    def fix(m):
        p=m.group(2)
        return hashlib.sha256(open(p,'rb').read()).hexdigest()+'  '+p
    i=text.index('## Sources'); j=text.index('```', text.index('```',i)+3)
    seg=re.sub(r'^([0-9a-f]{64})  (\S+)$', fix, text[i:j], flags=re.M)
    text=text[:i]+seg+text[j:]
    text=re.sub(r'Generated \S+ from commit `[0-9a-f]+`', f'Generated {now} from commit `{head}`', text, count=1)
    open(bundle,'w',encoding='utf-8').write(text)
    print(bundle, len(text))
files=sorted((f for f in subprocess.run(['git','ls-files','--deduplicate'],capture_output=True,text=True).stdout.splitlines() if f!='PUBLISHED-FILES.sha256' and os.path.exists(f)), key=lambda s:s.encode())
with open('PUBLISHED-FILES.sha256','w',newline='\n') as o:
    for f in files: o.write(hashlib.sha256(open(f,'rb').read()).hexdigest()+' *'+f+'\n')
print('manifest', len(files))
