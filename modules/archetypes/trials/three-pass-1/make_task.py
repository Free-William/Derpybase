import csv, random, datetime as dt, sys
from pathlib import Path
random.seed(31)
out = Path(sys.argv[1]); d = out/"data"
D = dt.date
branches = [("B1","Northgate","2025-01-01",""),("B2","Eastside","2025-01-01","2026-06-30"),("B2","Riverside","2026-07-01",""),("B3","Millpond","2025-01-01","")]
with open(d/"branches.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["branch_id","branch_name","valid_from","valid_to"]); w.writerows(branches)
cats = {"Power Tools":["drill","circular saw","sander","jigsaw"],"Garden":["hedge trimmer","tiller","pole saw","wheelbarrow"],
        "Hand Tools":["socket set","clamps","level"],"Kitchen":["dehydrator","stand mixer","canner"],"Ladders":["6ft ladder","12ft ladder"]}
variants = {"Power Tools":["Power Tools","Power tools","power-tools"]}
tools=[]; tid=1
for c,names in cats.items():
    for n in names:
        for b in ["B1","B2","B3"]:
            cat = random.choice(variants.get(c,[c])) if b=="B3" else c
            tools.append((f"T{tid:03d}",n,cat,b)); tid+=1
with open(d/"tools.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["tool_id","tool_name","category","home_branch_id"]); w.writerows(tools)
members=[]; mid=1
for b in ["B1","B2","B3"]:
    for i in range(60 if b!="B3" else 40):
        members.append([f"M{mid:04d}",f"member{mid}@example.org","community",b]); mid+=1
# 5 people registered at two branches (same email, different id)
for k in range(5):
    src=members[k*7]; members.append([f"M{mid:04d}",src[1],"community","B3" if src[3]!="B3" else "B1"]); mid+=1
members.append([f"M{mid:04d}","volunteer-desk@example.org","staff","B1"]); staff=f"M{mid:04d}"; mid+=1
members.append([f"M{mid:04d}","test@example.org","test","B2"]); testm=f"M{mid:04d}"; mid+=1
with open(d/"members.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["member_id","email","member_type","home_branch_id"]); w.writerows(members)
loans=[]; lid=1
def fmt(day,b):
    if b=="B3": return day.strftime("%d/%m/%Y")
    return day.isoformat()
for m in members:
    if m[2]!="community": continue
    n=random.randint(1,9)
    for _ in range(n):
        day=D(2026,1,1)+dt.timedelta(days=random.randint(0,364))
        b=m[3] if random.random()<0.85 else random.choice(["B1","B2","B3"])
        if b=="B2" and D(2026,8,1)<=day<=D(2026,8,31): b="B1"  # Riverside closed for flooding in August
        tool=random.choice([t for t in tools if t[3]==b])
        due=day+dt.timedelta(days=14)
        due_s="" if (b=="B2" and day<D(2026,3,1)) else due.isoformat()
        r=random.random()
        if day>D(2026,12,10) and r<0.5: ret=""
        elif r<0.12: ret=(due+dt.timedelta(days=random.randint(1,20))).isoformat()
        elif r<0.14 and day<D(2026,11,1): ret=""
        else: ret=(day+dt.timedelta(days=random.randint(1,14))).isoformat()
        loans.append([f"L{lid:05d}",m[0],tool[0],b,fmt(day,b),due_s,ret]); lid+=1
# staff bulk checkout for May tool drive (40 loans one day)
for i in range(40):
    tool=random.choice([t for t in tools if t[2] in ("Garden",)])
    day=D(2026,5,16); loans.append([f"L{lid:05d}",staff,tool[0],"B1",day.isoformat(),(day+dt.timedelta(days=2)).isoformat(),(day+dt.timedelta(days=2)).isoformat()]); lid+=1
for i in range(3):
    loans.append([f"L{lid:05d}",testm,tools[0][0],"B2","2026-09-0%d"%(i+1),"2026-09-15","2026-09-02"]); lid+=1
# swapped dates (return before checkout)
sw=random.sample([l for l in loans if l[6] and l[3]!="B3"],6)
for l in sw:
    l[6]=(D.fromisoformat(l[4])-dt.timedelta(days=random.randint(1,5))).isoformat()
random.shuffle(loans)
with open(d/"loans.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["loan_id","member_id","tool_id","branch_id","checkout_date","due_date","return_date"]); w.writerows(loans)
(d/"policy.md").write_text("""# Lending policy (excerpt, from the staff binder)
- Standard loan period is 14 days. Before 1 March 2026 Eastside wrote due dates on paper slips only.
- Millpond's front desk runs the old desktop app.
- Staff and test accounts exist for desk operations.
- Riverside (formerly Eastside) was closed in August 2026 after the flood; its members borrowed at Northgate.
""")
print(len(loans),"loans",len(members),"members")
