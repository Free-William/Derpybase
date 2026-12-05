/* ---- the expression language (mirrors rowapp.py Expr) ---- */
function lex(s){const t=[];let i=0;while(i<s.length){const c=s[i];
 if(/\s/.test(c)){i++;continue}
 if(c=="'"||c=='"'){let j=i+1;while(j<s.length&&s[j]!=c)j++;t.push({k:'s',v:s.slice(i+1,j)});i=j+1;continue}
 if(/[0-9]/.test(c)){const m=/^[0-9]*\.?[0-9]*(e[+-]?[0-9]+)?/i.exec(s.slice(i));t.push({k:'n',v:+m[0]});i+=m[0].length;continue}
 if(/[A-Za-z_]/.test(c)){let j=i;while(j<s.length&&/\w/.test(s[j]))j++;const w=s.slice(i,j);t.push(['and','or','not'].includes(w)?{k:'o',v:w}:w=='True'?{k:'n',v:true}:w=='False'?{k:'n',v:false}:{k:'id',v:w});i=j;continue}
 const two=s.slice(i,i+2);if(['==','!=','<=','>='].includes(two)){t.push({k:'o',v:two});i+=2;continue}
 if('<>+-*/(),'.includes(c)){t.push({k:'o',v:c});i++;continue}
 throw Error('bad character in '+s)}return t}
const PREC={or:1,and:2,'==':4,'!=':4,'<':4,'<=':4,'>':4,'>=':4,'+':5,'-':5,'*':6,'/':6};
function parse(src){const t=lex(src);let p=0;const peek=()=>t[p],next=()=>t[p++];
 function prim(){const x=next();if(!x)throw Error('unexpected end in '+src);
  if(x.k=='n'||x.k=='s')return{c:x.v};
  if(x.k=='o'&&x.v=='not')return{u:'not',a:expr(3)};
  if(x.k=='o'&&x.v=='-')return{u:'-',a:expr(7)};
  if(x.k=='o'&&x.v=='('){const e=expr(0);next();return e}
  if(x.k=='id'){if(peek()&&peek().v=='('){next();const args=[];while(peek()&&peek().v!=')'){args.push(expr(0));if(peek().v==',')next()}next();return{f:x.v,args}}return{n:x.v}}
  throw Error('unexpected '+x.v+' in '+src)}
 function expr(min){let l=prim();while(peek()&&peek().k=='o'&&PREC[peek().v]>=min&&PREC[peek().v]>min-1&&PREC[peek().v]){const op=next().v;const pr=PREC[op];
   if(pr==4){const ops=[op],args=[l,expr(pr+1)];while(peek()&&PREC[peek().v]==4){ops.push(next().v);args.push(expr(pr+1))}l={chain:ops,args};continue}
   const r=expr(pr+1);l={b:op,l,r}}return l}
 const e=expr(0);if(p<t.length)throw Error('trailing tokens in '+src);return e}
const num=v=>typeof v=='boolean'?+v:typeof v=='number'?v:(/^\s*-?(\d+\.?\d*|\.\d+)\s*$/.test(String(v))?parseFloat(v):0);
const realDate=v=>{const m=/^(\d{4})-(\d{2})-(\d{2})/.exec(String(v));if(!m)return NaN;const t=Date.UTC(+m[1],+m[2]-1,+m[3]),d=new Date(t);return d.getUTCMonth()==+m[2]-1&&d.getUTCDate()==+m[3]?t:NaN};
const days=(a,b)=>{const x=realDate(a),y=realDate(b);return isNaN(x)||isNaN(y)?'':Math.round((y-x)/864e5)};
function cmp(op,a,b){if(a===''||b===''){a=String(a);b=String(b)}else if(typeof a=='number'||typeof b=='number'){a=num(a);b=num(b)}else{a=String(a);b=String(b)}
 return op=='=='?a==b:op=='!='?a!=b:op=='<'?a<b:op=='<='?a<=b:op=='>'?a>b:a>=b}
function ev(n,e,c){if('c' in n)return n.c;if(n.n)return e[n.n]??'';
 if(n.chain){let a=ev(n.args[0],e,c);for(let i=0;i<n.chain.length;i++){const b=ev(n.args[i+1],e,c);if(!cmp(n.chain[i],a,b))return false;a=b}return true}
 if(n.u)return n.u=='not'?!ev(n.a,e,c):-num(ev(n.a,e,c));
 if(n.b){if(n.b=='and')return ev(n.l,e,c)&&ev(n.r,e,c)?true:false;if(n.b=='or')return ev(n.l,e,c)||ev(n.r,e,c)?true:false;
  const a=ev(n.l,e,c),b=ev(n.r,e,c);if(PREC[n.b]==4)return cmp(n.b,a,b);
  const x=num(a),y=num(b);return n.b=='+'?x+y:n.b=='-'?x-y:n.b=='*'?x*y:(y?x/y:0)}
 const a=n.args.map(x=>ev(x,e,c));
 switch(n.f){case'today':return c.today;case'abs':return Math.abs(num(a[0]));case'param':return num((c.app||{})[a[0]]??'');case'addhours':{const t=Date.parse(String(a[0]).slice(0,16)+':00Z');if(isNaN(t))return'';return new Date(t+Math.round(num(a[1])*60)*6e4).toISOString().slice(0,16)}case'bhours':return bhours(a[0],a[1],c.app,a[2]);case'baddhours':return baddhours(a[0],a[1],c.app,a[2]);case'cfg':return String((c.app||{})[a[0]]??'');case'me':return c.me||'';case'days':return days(a[0],a[1]);case'coalesce':return a.find(x=>x!==''&&x!=null)??'';
  case'iff':return a[0]?a[1]:a[2];case'num':return num(a[0]);case'hours':{const f=v=>Date.parse((String(v).includes('T')?String(v).slice(0,16):String(v).slice(0,10)+'T00:00')+':00Z');const x=f(a[0]),y=f(a[1]);return isNaN(x)||isNaN(y)?'':Math.round((y-x)/36e5*10)/10}
  case'concat':return a.map(x=>typeof x=='boolean'?String(x):x).join('');case'get':return(c.ents[a[0]]||{})[a[1]]??'';case'since':return(e._meta&&e._meta[a[0]]&&e._meta[a[0]].learned_at)||'';case'out':return((c.outgoing[e.id]||[]).find(l=>l.kind==a[0])||{}).to??''}
 const kids=(c.incoming[e.id+'|'+a[0]]||[]).map(s=>c.ents[s]).filter(Boolean);
 if(n.f=='incoming')return kids.length;
 if(n.f=='count_in')return kids.filter(x=>a.length<3||String(x[a[1]]??'')==String(a[2])).length;
 if(n.f=='sum_in')return kids.filter(x=>a.length<4||String(x[a[2]]??'')==String(a[3])).reduce((s,x)=>s+num(x[a[1]]),0);
 throw Error('unknown function '+n.f)}
/* business calendars (mirrors rowapp.py bhours/baddhours): cal_X 'HH:MM-HH:MM', hol_X 'YYYY-MM-DD|..', tz_X hours ahead */
function calOf(app,cal){const span=String((app||{})['cal_'+cal]??'');if(!cal||cal=='24x7'||!span.includes('-'))return null;const[s,e]=span.split('-');const m=x=>+x.slice(0,2)*60+ +x.slice(3,5);
 return{s:m(s),e:m(e),hol:new Set(String((app||{})['hol_'+cal]??'').split('|').filter(Boolean)),tz:Math.round(num((app||{})['tz_'+cal]??0)*60)}}
const tMin=v=>{v=String(v);const t=Date.parse((v.includes('T')?v.slice(0,16):v.slice(0,10)+'T00:00')+':00Z');return isNaN(t)?NaN:t/6e4};
const isWork=(dayMin,c)=>{const d=new Date(dayMin*6e4);const wd=d.getUTCDay();return wd>0&&wd<6&&!c.hol.has(d.toISOString().slice(0,10))};
function bhours(a,b,app,cal){const c=calOf(app,cal);if(!c)return ev({f:'hours',args:[{c:a},{c:b}]},{},{});const x=tMin(a)+c.tz,y=tMin(b)+c.tz;if(isNaN(x)||isNaN(y))return'';
 let m=0;for(let d=Math.floor(x/1440)*1440;d<=Math.floor(y/1440)*1440;d+=1440){if(!isWork(d,c))continue;const lo=Math.max(d+c.s,x),hi=Math.min(d+c.e,y);if(hi>lo)m+=hi-lo}
 return Math.floor(m/6+0.5)/10}
function baddhours(a,h,app,cal){const c=calOf(app,cal);if(!c)return ev({f:'addhours',args:[{c:a},{c:h}]},{},{});let cur=tMin(a)+c.tz;if(isNaN(cur))return'';let left=Math.round(num(h)*60);
 for(let i=0;i<4000;i++){const d=Math.floor(cur/1440)*1440;if(isWork(d,c)){const st=Math.max(cur,d+c.s),we=d+c.e;if(st<we){if(left<=we-st)return new Date((st+left-c.tz)*6e4).toISOString().slice(0,16);left-=we-st}}cur=d+1440}
 return''}
const PARSED={};const X=src=>PARSED[src]||(PARSED[src]=parse(src));

