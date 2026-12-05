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
  if(x.k=='id'){if(peek()&&peek().k=='o'&&peek().v=='('){next();const args=[];while(peek()&&!(peek().k=='o'&&peek().v==')')){args.push(expr(0));if(peek()&&peek().k=='o'&&peek().v==',')next()}next();return{f:x.v,args}}return{n:x.v}}
  throw Error('unexpected '+x.v+' in '+src)}
 function expr(min){let l=prim();while(peek()&&peek().k=='o'&&PREC[peek().v]>=min&&PREC[peek().v]>min-1&&PREC[peek().v]){const op=next().v;const pr=PREC[op];
   if(pr==4){const ops=[op],args=[l,expr(pr+1)];while(peek()&&PREC[peek().v]==4){ops.push(next().v);args.push(expr(pr+1))}l={chain:ops,args};continue}
   const r=expr(pr+1);l={b:op,l,r}}return l}
 const e=expr(0);if(p<t.length)throw Error('trailing tokens in '+src);return e}
const num=v=>typeof v=='boolean'?+v:typeof v=='number'?v:(/^\s*-?(\d+\.?\d*|\.\d+)\s*$/.test(String(v))?parseFloat(v):0);
const realDate=v=>{const m=/^(\d{4})-(\d{2})-(\d{2})/.exec(String(v));if(!m)return NaN;const t=Date.UTC(+m[1],+m[2]-1,+m[3]),d=new Date(t);return d.getUTCMonth()==+m[2]-1&&d.getUTCDate()==+m[3]?t:NaN};
const days=(a,b)=>{const x=realDate(a),y=realDate(b);return isNaN(x)||isNaN(y)?'':Math.round((y-x)/864e5)};
/* SERVICEDESK: calendars and clocks, mirroring rowapp.py (whole minutes; no calendar = around the clock) */
const _mins=v=>{v=String(v??'');if(v.length<10)return null;const t=Date.parse((v.includes('T')?v.slice(0,16):v.slice(0,10)+'T00:00')+':00Z');return isNaN(t)?null:Math.floor(t/6e4)};
const _fmt=m=>new Date(m*6e4).toISOString().slice(0,16);
const _lastSun=(y,m)=>{const d=new Date(Date.UTC(y,m-1,31));return d.getTime()-d.getUTCDay()*864e5};
const _off=(d,cal)=>{let o=cal.offset||0;if(cal.dst=='EU'){const t=d.getTime(),y=d.getUTCFullYear();if(_lastSun(y,3)<=t&&t<_lastSun(y,10))o+=60}return o};
const _win=(day,cal)=>{const d=new Date(day*6e4),wd=d.getUTCDay()||7;if(!cal.days.includes(wd)||cal.holidays.includes(d.toISOString().slice(0,10)))return null;const o=_off(d,cal);return[day+cal.start-o,day+cal.end-o]};
function _bmins(a,b,cal){const x=typeof a=='number'?a:_mins(a),y=typeof b=='number'?b:_mins(b);if(x==null||y==null||y<=x)return 0;if(!cal)return y-x;
 let tot=0;for(let day=x-((x%1440)+1440)%1440-1440;day<y+1440;day+=1440){const w=_win(day,cal);if(w)tot+=Math.max(0,Math.min(w[1],y)-Math.max(w[0],x))}return tot}
const _r1=m=>Math.floor(m/6+0.5)/10;
const bhours=(a,b,cal)=>_mins(a)==null||_mins(b)==null?'':_r1(_bmins(a,b,cal));
function bh_add(a,h,cal){const x=_mins(a);if(x==null||h==='')return'';let left=Math.round(num(h)*60);if(!cal)return _fmt(x+left);
 let day=x-((x%1440)+1440)%1440-1440;for(let i=0;i<3700;i++,day+=1440){const w=_win(day,cal);if(w){const s0=Math.max(w[0],x);if(s0<w[1]){if(left<=w[1]-s0)return _fmt(s0+left);left-=w[1]-s0}}}return''}
function cmp(op,a,b){if(a===''||b===''){a=String(a);b=String(b)}else if(typeof a=='number'||typeof b=='number'){a=num(a);b=num(b)}else{a=String(a);b=String(b)}
 return op=='=='?a==b:op=='!='?a!=b:op=='<'?a<b:op=='<='?a<=b:op=='>'?a>b:a>=b}
function ev(n,e,c){if('c' in n)return n.c;if(n.n)return e[n.n]??'';
 if(n.chain){let a=ev(n.args[0],e,c);for(let i=0;i<n.chain.length;i++){const b=ev(n.args[i+1],e,c);if(!cmp(n.chain[i],a,b))return false;a=b}return true}
 if(n.u)return n.u=='not'?!ev(n.a,e,c):-num(ev(n.a,e,c));
 if(n.b){if(n.b=='and')return ev(n.l,e,c)&&ev(n.r,e,c)?true:false;if(n.b=='or')return ev(n.l,e,c)||ev(n.r,e,c)?true:false;
  const a=ev(n.l,e,c),b=ev(n.r,e,c);if(PREC[n.b]==4)return cmp(n.b,a,b);
  const x=num(a),y=num(b);return n.b=='+'?x+y:n.b=='-'?x-y:n.b=='*'?x*y:(y?x/y:0)}
 const a=n.args.map(x=>ev(x,e,c));
 switch(n.f){case'today':return c.today;case'abs':return Math.abs(num(a[0]));case'param':return num((c.app||{})[a[0]]??'');case'me':return c.me||'';case'days':return days(a[0],a[1]);case'coalesce':return a.find(x=>x!==''&&x!=null)??'';
  case'iff':return a[0]?a[1]:a[2];case'num':return num(a[0]);case'hours':{const f=v=>Date.parse((String(v).includes('T')?String(v).slice(0,16):String(v).slice(0,10)+'T00:00')+':00Z');const x=f(a[0]),y=f(a[1]);return isNaN(x)||isNaN(y)?'':Math.round((y-x)/36e5*10)/10}
  case'concat':return a.map(x=>typeof x=='boolean'?String(x):x).join('');case'get':return(c.ents[a[0]]||{})[a[1]]??'';case'since':return(e._meta&&e._meta[a[0]]&&e._meta[a[0]].learned_at)||'';case'out':return((c.outgoing[e.id]||[]).find(l=>l.kind==a[0])||{}).to??'';
  case'lookup':{const L=c.lookups||{};return((L[a[0]+'\u0001'+a[1]])||{})[a[2]]??''}case'setting':return(c.app||{})[a[0]]??'';case'bhours':return bhours(a[0],a[1],(c.calendars||{})[a[2]]);case'bh_add':return bh_add(a[0],a[1],(c.calendars||{})[a[2]]);
  case'paused_hours':{const cal=(c.calendars||{})[a[0]];let tot=0;for(const[st,en0]of(e._pauses||[])){const en=a[1]?(en0&&en0<a[1]?en0:a[1]):en0;if(en&&st<en)tot+=_bmins(st,en,cal)}return _r1(tot)}}
 const kids=(c.incoming[e.id+'|'+a[0]]||[]).map(s=>c.ents[s]).filter(Boolean);
 if(n.f=='incoming')return kids.length;
 if(n.f=='count_in')return kids.filter(x=>a.length<3||String(x[a[1]]??'')==String(a[2])).length;
 if(n.f=='sum_in')return kids.filter(x=>a.length<4||String(x[a[2]]??'')==String(a[3])).reduce((s,x)=>s+num(x[a[1]]),0);
 throw Error('unknown function '+n.f)}
const PARSED={};const X=src=>PARSED[src]||(PARSED[src]=parse(src));

