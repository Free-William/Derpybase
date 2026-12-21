# Bottom-up roll-up for claude-opus estimate (2026-12-19). Run: python3 -I calc.py
wps = [ # id, name, low, likely, high, roles
("WP1","Kernel & row store",10,14,20,"Sr backend/DB eng, test eng"),
("WP2","Semantic-layer engine",7,10,16,"Data architect, backend eng"),
("WP3","Spec & governance tooling",5,8,12,"Architect/spec writer, DevOps"),
("WP4","Viz kit, geometry as rows",3,5,8,"Front-end viz eng"),
("WP5","Coordination bus",4,6,9,"Distributed-systems eng"),
("WP6","VM fleet & appliance",2,3,5,"DevOps/infra eng"),
("WP7","Assistant handover kit",4,6,10,"AI/agent eng, process designer"),
("WP8","Agent ops on user machines",5,7,11,"AI/agent eng, security eng, FE"),
("WP9","Installer, home app, shells",8,12,18,"Platform eng (Win/mac/Linux), Rust, mobile"),
("WP10","Row language",9,14,22,"Language/compiler eng, test eng"),
("WP11","Small helper models",3,5,8,"ML eng"),
("WP12","Studio core",18,26,38,"Sr FE x2, UX designer, BI SME"),
("WP13","Adaptive interface",8,12,18,"FE/interaction eng, visual/motion designer"),
("WP14","Flows, journeys, hybrids",9,14,20,"Viz eng"),
("WP15","Showcases",9,14,22,"FE, audio/MIDI eng, data eng"),
("WP16","Tableau/PBI round trip",5,7,11,"BI file-format eng (Tableau+TOM)"),
("WP17","In-tool plugins",3,5,8,"Extension/custom-visual dev"),
("WP18","BI modules",11,16,24,"BI eng, Tableau/PBI SME"),
("WP19","Security, pipelines, interchange",11,16,24,"Data eng, security eng, dbt SME"),
("WP20","Synthetic data & harnesses",8,12,18,"Data eng, health-claims SME, QA"),
("WP21","Docs, site, media",15,22,32,"Tech writers, video/GIF producer, designer"),
("Shared","Shared tooling/CI/generators",6,10,15,"DevOps, build eng"),
]
OH=(0.12,0.15,0.20)  # PM, architecture, QA lead overhead
tot=[sum(w[i] for w in wps) for i in (2,3,4)]
tot=[t*(1+o) for t,o in zip(tot,OH)]
print("direct",[sum(w[i] for w in wps) for i in (2,3,4)],"with overhead",[round(t) for t in tot])
# COCOMO II schedule: TDEV=3.67*PM^(0.28+0.2*(E-0.91)), E=1.10
for t in tot: print("TDEV",round(3.67*t**(0.28+0.2*(1.10-0.91)),1),"avg team",round(t/(3.67*t**0.318),1))
H=160
firms={"US boutique":(165,1.0),"Offshore":(45,1.30),"Large SI":(275,1.20)}
for f,(r,m) in firms.items():
    print(f, r, [round(t*m*H*r/1e6,2) for t in tot])
# Savings personas: (licence, connector/semantic, staff hours, wrong numbers), switching (lo,likely,hi)
P={
"District 500 students":(1500,500,6000,2000,(4e3,8e3,15e3)),
"University IR team":(20000,3000,33000,15000,(40e3,60e3,100e3)),
"Nonprofit 40 staff":(1000,500,6000,3000,(5e3,10e3,15e3)),
"Small business 25":(800,1500,3000,2500,(3e3,5e3,8e3)),
"State Medicaid unit":(75000,40000,143000,250000,(300e3,600e3,1.2e6)),
}
for k,v in P.items(): print(k, sum(v[:4]))
N={"District 500 students":(19183,.05),"University IR team":(3900,.05),"Nonprofit 40 staff":(60000,.03),"Small business 25":(654501,.02),"State Medicaid unit":(56,.10)}
nat=0;sw=0
for k,(n,a) in N.items():
    s=sum(P[k][:4]);nat+=n*a*s;sw+=n*a*P[k][4][1]
    print(k,n,a,round(n*a),round(n*a*s/1e6,1))
print("national $M/yr",round(nat/1e6,1),"one-time switching $M",round(sw/1e6,1))
for scale in (0.25,1,3): print("adoption x",scale,round(nat*scale/1e6))
