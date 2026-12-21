import math
# WP: (product, test, extra_PM_nonlines low/likely/high, risk multiplier by maturity)
wp={1:(8.1,3.1,0),2:(2.6,.17,1),3:(2.0,2.0,2),4:(2.5,1.4,0),5:(3.8,1.9,0),6:(1.9,.5,0),7:(2.5,1.6,3),8:(4.1,1.5,0),
9:(8.1,2.0,0),10:(7.8,1.9,2),11:(4.5,.7,4),12:(13,5,6),13:(6,3.1,1),14:(10.3,2.5,3),15:(12,3,4),16:(2,1.5,0),17:(1.4,1.3,0),
18:(10,3.5,0),19:(10,2,2),20:(7,2.5,10),21:(0,0,22)}
# maturity cost factor (demo cheaper than prototype; experiment=spikes)
mf={1:1,2:1,3:.9,4:1,5:.7,6:.6,7:1,8:.7,9:.85,10:.9,11:.8,12:1,13:1,14:1,15:.7,16:1,17:1,18:.8,19:.7,20:1,21:1}
SF=[4.96,3.04,4.24,3.29,6.24]      # PREC low,FLEX nom,RESL nom,TEAM nom,PMAT low
E=0.91+0.01*sum(SF)
EM=dict(RELY=.92,DATA=1.0,CPLX=1.17,RUSE=1.0,DOCU=1.11,TIME=1.0,STOR=1.0,PVOL=1.0,ACAP=1.0,PCAP=1.0,APEX=.95,PLEX=1.0,LTEX=.91,PCON=1.0,TOOL=.90,SITE=1.0)
em=math.prod(EM.values())
def pm(k,e=E,m=em,A=2.94): return A*k**e*m
tot=sum(p+0.4*t for p,t,_ in wp.values())
print("E",round(E,3),"EM",round(em,3))
for name,k,f in[("low",.8,.85),("likely",1,1),("high",1.2,1.25)]:
    ksloc=(0.8*sum(p for p,t,_ in wp.values())+0.4*0.8*sum(t for p,t,_ in wp.values()))*k  # 0.8 physical->logical
    P=pm(ksloc)*f
    tdev=3.67*(P**(0.28+0.2*(E-0.91)))
    print(name,"effKSLOC",round(ksloc,1),"PM(code)",round(P),"TDEV",round(tdev,1),"avg team",round(P/tdev,1))
# per-WP split of likely: share of code PM by effective size * maturity factor, plus non-code PM
ksl=0.8*sum(p+0.4*t for p,t,_ in wp.values()); P=pm(ksl)
w={i:(p+0.4*t)*mf[i] for i,(p,t,_) in wp.items()}; sw=sum(w.values())
rows=[];T=0
for i,(p,t,x) in wp.items():
    l=P*w[i]/sw*0.85+x   # 0.85 renormalise for maturity discount
    rows.append((i,round(l,1)));T+=l
print(rows,"total likely",round(T))
