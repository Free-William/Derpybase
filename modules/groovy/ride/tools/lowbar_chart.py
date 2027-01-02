# Draws pictures/lowbar.png from rows/lowbar.csv: each of the low bar's 48 features, its score and ours.
# python3 tools/lowbar_chart.py  (run from modules/groovy/ride; needs matplotlib)
import csv, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
rows=list(csv.DictReader(open('rows/lowbar.csv')))
areas=[]; [areas.append(r['area']) for r in rows if r['area'] not in areas]
col={'built':'#2a9d8f','partial':'#e9c46a','held':'#5c6370'}
fig,ax=plt.subplots(figsize=(11,4.6),dpi=150); fig.patch.set_facecolor('#14161c'); ax.set_facecolor('#14161c')
for yi,(who,key) in enumerate([('Antigravity (the low bar)','antigravity'),('Our ride build','ours')]):
    for i,r in enumerate(rows):
        ax.add_patch(plt.Rectangle((i+0.06,1-yi+0.08),0.88,0.8,color=col[r[key]]))
    c={s:sum(r[key]==s for r in rows) for s in col}
    ax.text(-0.5,1-yi+0.48,f"{who}\n{c['built']} built · {c['partial']} partial · {c['held']} held",ha='right',va='center',color='#e6e6e6',fontsize=10)
x=0
for a in areas:
    n=sum(r['area']==a for r in rows); k=globals().setdefault('k',0); ax.text(x+n/2,-0.12-(0.32 if n<=3 and k%2 else 0),a,ha='center',va='top',color='#aab',fontsize=8); globals()['k']=k+1; x+=n
ax.set_xlim(-0.2,48.2); ax.set_ylim(-0.9,2.2); ax.axis('off')
for i,s in enumerate(col): ax.add_patch(plt.Rectangle((30+i*6,1.95),0.8,0.2,color=col[s])); ax.text(31+i*6,2.05,s,color='#ccc',va='center',fontsize=9)
fig.text(0.02,0.95,"Groovy low bar: the 48 Logic + FL features Antigravity's blind build scored",color='#fff',fontsize=12)
plt.subplots_adjust(left=0.24,right=0.99,top=0.88,bottom=0.05)
plt.savefig('pictures/lowbar.png',facecolor=fig.get_facecolor())
