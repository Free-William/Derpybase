import sys,os,csv,random,sqlite3,zipfile,re,uuid
from xml.sax.saxutils import escape
D=sys.argv[1]; sys.path.insert(0,D+"/src/modules/bitflags"); os.chdir(D+"/src/modules/bitflags")
import bitflags as B, synth
random.seed(30)
# A: widths
A=[]
for W in range(1,63):
    vals={0,2**W-1,2**(W-1),2**(W-1)-1}|{random.getrandbits(W)|(1<<(W-1)) for _ in range(20)}
    for v in sorted(vals):
        for b in range(W): A.append((W,b,v,2**b,(v>>b)&1))
with open(D+"/widths.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow("lane_bits,bit,v,mask,expect".split(",")); w.writerows(A)
# B: members
R=B.Rows(); P={}
robots=[]; members,claims=synth.build(3000,robots=robots)
t,h=B.derive(R,"chronic",members,claims,synth.AS_OF,R.sets["chronic"]["version"]); P["chronic"]=B.pack(R,"chronic",t,h)
pr=synth.profile(robots); print("profile returns",type(pr),len(pr))
pt,ph=(pr if isinstance(pr,tuple) else (pr,[])); P["profile"]=B.pack(R,"profile",pt,ph)
ents=sorted(set(P["chronic"])|set(P["profile"])); pl=("yes","known","held","approved")
cols=["member"]+["%s_%s"%(s,p) for s in P for p in pl]
rows=[[e]+[P[s].get(e,{}).get(p,0) for s in P for p in pl] for e in ents]
F=[r for s in P for r in csv.DictReader(open("views/fields-%s.csv"%s,encoding="utf-8"))]
db=sqlite3.connect(":memory:"); db.execute("create table members(%s)"%",".join(cols)); db.executemany("insert into members values(%s)"%",".join("?"*len(cols)),rows)
exp=[db.execute("select %s from members order by rowid"%r["sql"]).fetchall() for r in F]
xc=["x%02d"%i for i in range(len(F))]
with open(D+"/members.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(cols+xc); w.writerows([r+[exp[i][n][0] for i in range(len(F))] for n,r in enumerate(rows)])
print("widths rows",len(A),"members",len(rows),"fields",len(F))
with open(D+"/fields.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["x","set","field","tableau","powerbi"]); w.writerows([xc[i],r["set"],r["field"],r["tableau"],r["powerbi"]] for i,r in enumerate(F))
# Tableau workbook
def wb(name,csvname,colt,calcs,rowdim):
    ds="federated."+uuid.uuid5(uuid.NAMESPACE_URL,name).hex[:28]; cn="textscan."+uuid.uuid5(uuid.NAMESPACE_URL,name+"c").hex[:28]; oid=csvname+"_"+uuid.uuid5(uuid.NAMESPACE_URL,name+"o").hex.upper()
    a=lambda s: escape(s,{'"':"&quot;"})
    cx="".join('<column datatype="%s" name="%s" ordinal="%d" />'%(t,c,i) for i,(c,t) in enumerate(colt))
    rel='<relation connection="%s" name="%s" table="[%s]" type="table"><columns character-set="UTF-8" header="yes" locale="en_US" separator=",">%s</columns></relation>'%(cn,csvname,csvname.replace(".","#"),cx)
    md="".join('<metadata-record class="column"><remote-name>%s</remote-name><remote-type>%s</remote-type><local-name>[%s]</local-name><parent-name>[%s]</parent-name><remote-alias>%s</remote-alias><ordinal>%d</ordinal><local-type>%s</local-type><aggregation>%s</aggregation><contains-null>true</contains-null>%s<object-id>[%s]</object-id></metadata-record>'%(c,"20" if t=="integer" else "129",c,csvname,c,i,t,"Sum" if t=="integer" else "Count","" if t=="integer" else '<collation flag="0" name="LEN_RUS" />',oid) for i,(c,t) in enumerate(colt))
    col="".join('<column caption="%s" datatype="%s" name="[%s]" role="dimension" type="nominal" />'%(c,t,c) for c,t in colt)
    cal="".join('<column caption="%s" datatype="integer" name="[%s]" role="measure" type="quantitative"><calculation class="tableau" formula="%s" /></column>'%(a(cap),n,a(fx)) for n,cap,fx in calcs)
    dep=cal+"".join('<column caption="%s" datatype="%s" name="[%s]" role="dimension" type="nominal" />'%(c,t,c) for c,t in colt)
    ci="".join('<column-instance column="[%s]" derivation="User" name="[usr:%s:qk]" pivot="key" type="quantitative" />'%(n,n) for n,_,_ in calcs)
    r=""
    if rowdim: ci+='<column-instance column="[%s]" derivation="None" name="[none:%s:ok]" pivot="key" type="ordinal" />'%(rowdim,rowdim); r="[%s].[none:%s:ok]"%(ds,rowdim)
    cs=["[%s].[usr:%s:qk]"%(ds,n) for n,_,_ in calcs]; cx2=cs[0] if len(cs)==1 else "("+" + ".join(cs)+")"
    if len(cs)>2: cx2="("+cs[0]+" + "+"("+" + ".join(cs[1:])+"))" if len(cs)==3 else cx2
    x='''<?xml version='1.0' encoding='utf-8' ?>
<workbook original-version="18.1" source-build="2025.1.10 (20251.25.1121.1650)" source-platform="win" version="18.1"><document-format-change-manifest><AnimationOnByDefault /><MarkAnimation /><ObjectModelEncapsulateLegacy /><ObjectModelTableType /><SchemaViewerObjectModel /><SheetIdentifierTracking /><WindowsPersistSimpleIdentifiers /></document-format-change-manifest><datasources><datasource inline="true" version="18.1" caption="%s" name="%s"><connection class="federated"><named-connections><named-connection caption="%s" name="%s"><connection class="textscan" directory="Data/derpy" filename="%s" password="" server="" /></named-connection></named-connections><relation type="collection">%s</relation><cols>%s</cols><metadata-records>%s</metadata-records></connection><aliases enabled="yes" /><column caption="%s" datatype="table" name="[__tableau_internal_object_id__].[%s]" role="measure" type="quantitative" />%s%s<layout dim-ordering="alphabetic" measure-ordering="alphabetic" show-structure="true" /><object-graph><objects><object caption="%s" id="%s"><properties context="">%s</properties></object></objects><relationships /></object-graph></datasource></datasources><worksheets><worksheet name="Check"><table><view><datasources><datasource caption="%s" name="%s" /></datasources><datasource-dependencies datasource="%s">%s%s</datasource-dependencies><aggregation value="true" /></view><style /><panes><pane selection-relaxation-option="selection-relaxation-allow"><view><breakdown value="auto" /></view><mark class="Automatic" /></pane></panes><rows>%s</rows><cols>%s</cols></table><simple-id uuid="{%s}" /></worksheet></worksheets><windows source-height="30"><window class="worksheet" name="Check" maximized="true"><cards><edge name="left"><strip size="160"><card type="pages" /><card type="filters" /><card type="marks" /></strip></edge><edge name="top"><strip size="2147483647"><card type="columns" /></strip><strip size="2147483647"><card type="rows" /></strip><strip size="31"><card type="title" /></strip></edge></cards><simple-id uuid="{%s}" /></window></windows></workbook>'''%(name,ds,name,cn,csvname,rel,"".join('<map key="[%s]" value="[%s].[%s]" />'%(c,csvname,c) for c in sorted(c for c,_ in colt)),md,name,oid,col,cal,name,oid,rel,name,ds,ds,dep,ci,r,cx2,str(uuid.uuid5(uuid.NAMESPACE_URL,name+"w")).upper(),str(uuid.uuid5(uuid.NAMESPACE_URL,name+"v")).upper())
    import xml.dom.minidom as M; M.parseString(x.encode())
    z=zipfile.ZipFile(D+"/"+name+".twbx","w",zipfile.ZIP_DEFLATED); z.writestr(name+".twb",x); z.write(D+"/"+csvname,"Data/derpy/"+csvname); z.close()
lit="CASE [bit] "+" ".join("WHEN %d THEN DIV([v], %d) %% 2"%(b,2**b) for b in range(62))+" END"
wb("bits-widths","widths.csv",[(c,"integer") for c in ("lane_bits","bit","v","mask","expect")],[("Calc_rows","Rows checked","SUM(1)"),("Calc_wcol","Wrong (mask column)","SUM(IIF(DIV([v],[mask]) % 2 = [expect],0,1,1))"),("Calc_wlit","Wrong (mask typed in)","SUM(IIF(("+lit+") = [expect],0,1,1))")],"lane_bits")
mis=" + ".join("SUM(IIF((%s) = [%s],0,1,1))"%(r["tableau"],xc[i]) for i,r in enumerate(F))
wb("bits-members","members.csv",[("member","string")]+[(c,"integer") for c in cols[1:]]+[(c,"string") for c in xc],[("Calc_rows","Answers checked","SUM(%d)"%len(F)),("Calc_wrong","Wrong answers",mis)],None)

wb("bits-control","widths.csv",[(c,"integer") for c in ("lane_bits","bit","v","mask","expect")],[("Calc_wcol","Wrong (whole numbers)","SUM(IIF(DIV([v],[mask]) % 2 = [expect],0,1,1))"),("Calc_ctl","Wrong (control: forced through decimals)","SUM(IIF(DIV(INT(FLOAT([v])),[mask]) % 2 = [expect],0,1,1))")],"lane_bits")
