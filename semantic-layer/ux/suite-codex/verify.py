"""Run with Python 3. No dependencies. --build regenerates only this fixture directory."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def write(path, header, rows):
    with (ROOT / path).open("w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(header.split())
        out.writerows(rows)

def read(path):
    with (ROOT / path).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

def build():
    write("rows/datasets.csv", "dataset label about", [
        ("encores", "Night trains", "Synthetic ticket counts by month and route"),
        ("stops", "Station poll", "Synthetic single-choice poll with one zero"),
        ("echo", "Same fields, new units", "Synthetic parcel counts for the same routes"),
        ("shop","Workshop ledger","Synthetic gross profit by department")])
    fields = []
    for dataset, unit in [("encores","tickets"), ("echo","parcels")]:
        fields.extend([(dataset,"month","time","Month","","Month start"),
                       (dataset,"route","dim","Route","","Service name"),
                       (dataset,"actual","measure","Actual",unit,"Sum across routes and months")])
        if dataset == "encores":
            for i in range(1,301):
                fields.append((dataset,f"trial_{i:03}","measure",f"Trial {i:03}",unit,"Alternative forecast"))
        fields.append((dataset,"target","measure","Target",unit,"Scheduled volume"))
        names = [r[1] for r in fields if r[0] == dataset]
        rows = []
        for m in range(1,13):
            for j, route in enumerate(["Harbor, East","Orchard","Summit"]):
                target = 100 + m*5 + j*20
                actual = target + (m-6)*(j+1)
                if dataset == "echo":
                    rows.append([f"2026-{m:02}-01",route,actual*2,target*2])
                else:
                    trials = [target + (i*m+j)%37 - 18 for i in range(1,301)]
                    rows.append([f"2026-{m:02}-01",route,actual,*trials,target])
        write(f"data/{dataset}.csv"," ".join(names),rows)
    fields.extend([("stops","station","dim","Station","","Station name"),
                   ("stops","votes","measure","Votes","votes","One vote per respondent")])
    write("data/stops.csv","station votes",[("Harbor, East",0),("Orchard",7),("Summit",7),("North",2)])
    fields.extend([("shop","month","time","Month","","Month start"),
                   ("shop","department","dim","Department","","Product family"),
                   ("shop","profit","measure","Profit","USD","Revenue less cost")])
    write("data/shop.csv","month department profit",
          [(f"2026-{m:02}-01",d, -3400 if m==11 and j==0 else 400+((m*673+j*409)%2100))
           for m in range(1,13) for j,d in enumerate(["Ceramics","Prints","Glass"])])
    write("rows/fields.csv","dataset field kind label unit about",fields)

def verify():
    fields = read("rows/fields.csv")
    assert [d["dataset"] for d in read("rows/datasets.csv")] == ["encores","stops","echo","shop"]
    for dataset, width, count in [("encores",304,36),("stops",2,4),("echo",4,36),("shop",3,36)]:
        rows = read(f"data/{dataset}.csv")
        meta = [f for f in fields if f["dataset"] == dataset]
        assert len(meta) == width and len(rows) == count
        assert list(rows[0]) == [f["field"] for f in meta]
        assert all(None not in r and None not in r.values() for r in rows)
        if dataset == "shop":
            assert [r["profit"] for r in rows if r["month"]=="2026-11-01" and r["department"]=="Ceramics"] == ["-3400"]
            continue
        if dataset == "stops":
            assert sorted(int(r["votes"]) for r in rows) == [0,2,7,7]
            continue
        k = 2 if dataset == "echo" else 1
        assert meta[-1]["unit"] == ("tickets" if k == 1 else "parcels")
        for route, totals in [(None,(5526,5490)),("Harbor, East",(1596,1590)),("Orchard",(1842,1830)),("Summit",(2088,2070))]:
            selected = [r for r in rows if route is None or r["route"] == route]
            assert tuple(sum(int(r[c]) for r in selected) for c in ("actual","target")) == tuple(k*t for t in totals)
        assert len(set((r["month"],r["route"]) for r in rows)) == 36
    print("PASS: 4 datasets, 313 field definitions, 112 records, route sums, units, zero and tie")

if __name__ == "__main__":
    if sys.argv[1:] == ["--build"]:
        build()
    verify()
