import json,sys,collections,re,os
R,H=sys.argv[1:3]; os.chdir(R); sys.path[:0]=[R+"/modules/"+m for m in ("pocket-kin/train","cloud-trials/conditions","derpish","pocket-kin")]
import kin, pairing as P, translator as X
N=["hearth-base","hearth-tuned","hearth-base-pack","hearth-tuned-pack"]
L=lambda p:[json.loads(l) for l in open(p,encoding="utf-8")]
h=L(H+"/hearth-data/held.jsonl"); A=[[x["answer"] for x in L(f"{H}/{n}.jsonl")] for n in N]
num=lambda s:re.sub(r"\s*\[(?:here|as provided): [^\]]*\]","",re.sub(r"(^|(?<=[!?.] ))\s*\d+\.\s*","",s,flags=re.M)).strip()
core=lambda s:num(re.sub(r"^(?:\W*(?:go go|okay okay)\W*)+","",s,flags=re.I))
T=collections.Counter(); of=collections.Counter()
gold=collections.defaultdict(list)
def st(s):
    try:
        j=json.loads(re.search(r"\{.*\}",s,re.S).group(0)); return X.steps_of("\n".join(P.lines_of(j["steps"])))
    except Exception: return None
for e in h:
    if e["kind"]=="plan steps": gold[e["messages"][1]["content"]].append(st(e["messages"][-1]["content"]))
for i,e in enumerate(h):
    k=e["kind"]; w=e["messages"][-1]["content"]
    for j in range(4):
        a=A[j][i]
        if k in("slice write","slice say little","slice read"): T[k+" fair",j]+=kin.same(num(a),num(w)); of[k+" fair"]+=j==0
        if k=="voice": T["voice fair, greeting may differ",j]+=kin.same(core(a),core(w)); of["voice fair, greeting may differ"]+=j==0
        if k=="plan steps":
            s=st(a); G=gold[e["messages"][1]["content"]]
            n="one accepted" if len({str(g) for g in G})==1 else "several accepted"
            for nm,v in (("plan reads",s is not None),("plan matches a gold",s is not None and s in G),("plan is one your-way step",s is not None and len(s)==1 and s[0][0]=="your way")):
                T[f"{nm} ({n})",j]+=v; of[f"{nm} ({n})"]+=j==0
for k in of: print(k,of[k],*[T[k,j] for j in range(4)])
c=collections.Counter(e["messages"][1]["content"] for e in h if e["kind"]=="character"); print("character questions",len(c),"of",sum(c.values()))
tr={e["messages"][1]["content"]:e["messages"][-1]["content"] for e in L(H+"/hearth-data/train.jsonl")}
ans=[A[1][i] for i,e in enumerate(h) if e["kind"]=="character"]; print("trained character answers",collections.Counter(ans).most_common(6)); print("copied word for word from training:",sum(a in tr.values() for a in ans))