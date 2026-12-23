"""Write out/page.html: every sketch's climb from its trail rows, shown two ways (UX rule: two heavily varied takes).

Ladder: the eight stages as a staircase; each move is a card on its step, coloured by who made it.
Tape:   one horizontal strip per run; moves are ticks along it, and a hover or focus opens what it saw and made.
Both read the same rows (out/<run>/trail.csv, open.csv, forks.csv, build.csv). Run refine.py --write first.
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "semantic-layer", "ux", "pagekit"))
import pagekit  # noqa: E402  (the one page filler: tools/dup-scan)


def rows(p):
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main():
    stages = [r["stage"] for r in rows(os.path.join(HERE, "rows", "stages.csv"))]
    runs = []
    for name in sorted(os.listdir(OUT)):
        d = os.path.join(OUT, name)
        if not os.path.isdir(d):
            continue
        sk = name.split("-round")[0]
        lines = [r["text"] for r in rows(os.path.join(HERE, "sketches", sk, "sketch.csv"))]
        runs.append(dict(name=name, idea=" / ".join(lines), trail=rows(os.path.join(d, "trail.csv")),
                         open=rows(os.path.join(d, "open.csv")), build=rows(os.path.join(d, "build.csv")),
                         forks=rows(os.path.join(d, "forks.csv"))))
    page = pagekit.fill(TEMPLATE, {"__DATA__": pagekit.js(dict(stages=stages, runs=runs), ensure_ascii=False)}, "refine page")
    pagekit.write(os.path.join(OUT, "page.html"), page)
    print("wrote out/page.html (%d runs)" % len(runs))


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Refine a loose idea into Derpish: the climb</title>
<meta name="claude:search" content="Shows how a loose code idea climbs, one recorded move at a time, from plain words to compiled Python or SQL. Pick a run and switch between a staircase view of the stages and a timeline strip; hover any move to see what it saw and made, which forms were built and which decision rows were written. Like a build log or a git history drawn as a ladder.">
<style>
:root{--bg:#f7f4ee;--ink:#1d1b18;--soft:#5b564d;--rule:#2f6f5e;--person:#a3471b;--model:#4b4fa8;--hold:#8a1c3a;--card:#fff;--line:#d9d2c4}
@media (prefers-color-scheme:dark){:root{--bg:#16181a;--ink:#ecebe7;--soft:#a9a59c;--rule:#6cc3a8;--person:#f0965f;--model:#9fa3f5;--hold:#f2809d;--card:#202326;--line:#343a3e}}
*{box-sizing:border-box}body{margin:0;font:15px/1.45 system-ui,sans-serif;background:var(--bg);color:var(--ink)}
header{padding:14px 18px;display:flex;gap:12px;align-items:center;flex-wrap:wrap;border-bottom:1px solid var(--line)}
h1{font-size:18px;margin:0 12px 0 0}select,button{font:inherit;padding:6px 10px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer;transition:transform .12s ease,box-shadow .12s ease}
button:hover,select:hover{box-shadow:0 2px 0 var(--line)}button:active{transform:translateY(1px)}button[aria-pressed=true]{border-color:var(--rule);box-shadow:inset 0 0 0 2px var(--rule)}
main{display:grid;grid-template-columns:1fr 300px;gap:0;min-height:calc(100vh - 60px)}
#stage{padding:16px 18px;overflow:auto}aside{border-left:1px solid var(--line);padding:14px;font-size:13.5px;overflow:auto}
.idea{font-style:italic;color:var(--soft);margin:0 0 12px}.legend span{display:inline-flex;align-items:center;gap:5px;margin-right:12px;font-size:13px}
.dot{width:10px;height:10px;border-radius:50%;display:inline-block}.rule{background:var(--rule)}.person{background:var(--person)}.model{background:var(--model)}.hold{background:var(--hold)}
/* ladder */
.ladder{display:flex;flex-direction:column;gap:6px}.step{display:grid;grid-template-columns:110px 1fr;gap:10px;align-items:start;opacity:0;transform:translateX(-8px);animation:in .35s ease forwards}
.step .name{font-weight:600;padding-top:6px;color:var(--soft);text-align:right}.step.reached .name{color:var(--ink)}
.cards{display:flex;flex-wrap:wrap;gap:6px;padding:4px 0 8px;border-left:3px solid var(--line);padding-left:10px}.step.reached .cards{border-color:var(--rule)}
.card{background:var(--card);border:1px solid var(--line);border-left:5px solid var(--rule);border-radius:8px;padding:5px 8px;max-width:360px;cursor:pointer;transition:transform .15s ease,box-shadow .15s ease}
.card:hover,.card:focus{transform:translateY(-2px);box-shadow:0 4px 10px rgba(0,0,0,.12);outline:none}.card.person{border-left-color:var(--person)}.card.model{border-left-color:var(--model)}.card.hold{border-left-color:var(--hold)}
.card b{display:block;font-size:12.5px}.card small{color:var(--soft)}
/* tape */
.tape{position:relative;height:150px;margin:30px 0 10px}.lane{position:absolute;left:0;right:0;top:70px;height:4px;background:var(--line);border-radius:2px}
.fill{position:absolute;left:0;top:70px;height:4px;background:var(--rule);border-radius:2px;width:0;transition:width .8s cubic-bezier(.2,.8,.2,1)}
.tick{position:absolute;top:58px;width:28px;height:28px;margin-left:-14px;border-radius:50%;border:3px solid var(--card);background:var(--rule);cursor:pointer;transition:transform .15s ease}
.tick.person{background:var(--person)}.tick.model{background:var(--model)}.tick.hold{background:var(--hold);border-radius:4px}.tick:hover,.tick:focus{transform:scale(1.25);outline:none}
.slab{position:absolute;top:96px;font-size:11.5px;color:var(--soft);transform:translateX(-50%);white-space:nowrap}.mlab{position:absolute;top:24px;font-size:11.5px;transform:translateX(-50%) rotate(-28deg);transform-origin:left bottom;white-space:nowrap}
.pulse{animation:pulse 1.6s ease-in-out infinite}
@keyframes in{to{opacity:1;transform:none}}@keyframes pulse{50%{box-shadow:0 0 0 7px rgba(138,28,58,.18)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}.step{opacity:1;transform:none}}
dl{margin:0}dt{font-weight:600;margin-top:8px}dd{margin:2px 0 0}code{font-size:12px;white-space:pre-wrap;word-break:break-word}
table{border-collapse:collapse;width:100%;font-size:12.5px}td,th{border-bottom:1px solid var(--line);padding:3px 4px;text-align:left}
@media (max-width:800px){main{grid-template-columns:1fr}aside{border-left:0;border-top:1px solid var(--line)}}
</style></head><body>
<header><h1>Loose idea &rarr; compiled Derpish</h1>
<label>Run <select id="run"></select></label>
<span role="group" aria-label="View"><button id="vLadder" aria-pressed="true">Ladder</button> <button id="vTape" aria-pressed="false">Tape</button></span>
<button id="snd" aria-pressed="false" title="Soft click on hover (off by default)">Sound off</button>
<span class="legend"><span><i class="dot rule"></i>rule</span><span><i class="dot person"></i>person</span><span><i class="dot model"></i>model</span><span><i class="dot hold"></i>held / open</span></span>
</header>
<main><section id="stage" aria-live="polite"></section><aside id="side"><p>Pick a move to see what it saw and what it made. The examples use invented shop orders.</p></aside></main>
<script>
const D=__DATA__;let view=localStorage.getItem('refine-view')||'ladder',sound=localStorage.getItem('refine-sound')==='on',ac=null;
const $=s=>document.querySelector(s),esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function click(){if(!sound)return;ac=ac||new AudioContext();const o=ac.createOscillator(),g=ac.createGain();o.frequency.value=660;g.gain.setValueAtTime(.04,ac.currentTime);g.gain.exponentialRampToValueAtTime(.0001,ac.currentTime+.08);o.connect(g).connect(ac.destination);o.start();o.stop(ac.currentTime+.09)}
const who=t=>t.move==='hold gap'?'hold':(t.by.includes('person')?'person':t.by.includes('model')?'model':'rule');
function runs(){const s=$('#run');D.runs.forEach((r,i)=>{const o=document.createElement('option');o.value=i;o.textContent=r.name;s.append(o)});s.onchange=draw}
function side(r,t){let h='';if(t){h+=`<dl><dt>${esc(t.stage)} &middot; ${esc(t.move)}</dt><dd>by ${esc(t.by)}${t.deterministic==='yes'?' (deterministic)':''}</dd><dt>Saw</dt><dd><code>${esc(t.saw)}</code></dd><dt>Made</dt><dd><code>${esc(t.made)}</code></dd></dl>`}
 if(r.open.length)h+='<dt>Waiting on</dt>'+r.open.map(o=>`<dd>${esc(o.question)}</dd>`).join('');
 if(r.build.length)h+='<dt>Built forms</dt><table><tr><th>form</th><th>built</th><th>agrees</th><th>runs</th></tr>'+r.build.map(b=>`<tr><td>${esc(b.form)}</td><td>${esc(b.built)}${b.reason?' &ndash; '+esc(b.reason):''}</td><td>${esc(b.agrees)}</td><td>${b.runs?'&#9654;':''}</td></tr>`).join('')+'</table>';
 const f=r.forks.filter(x=>['chose','why','picked_by','note'].includes(x.attr));if(f.length)h+='<dt>Decision rows</dt>'+f.map(x=>`<dd><b>${esc(x.attr)}</b> ${esc(x.value)}</dd>`).join('');
 $('#side').innerHTML=h}
function draw(){const r=D.runs[$('#run').value],st=$('#stage');const reached=D.stages.indexOf(r.trail.length?r.trail[r.trail.length-1].stage:'loose');
 st.innerHTML=`<p class="idea">&ldquo;${esc(r.idea)}&rdquo;</p>`;
 if(view==='ladder'){const L=document.createElement('div');L.className='ladder';D.stages.forEach((s,i)=>{const row=document.createElement('div');row.className='step'+(i<=reached&&(r.open.length===0||i<reached||!r.open.length)?' reached':'');row.style.animationDelay=(i*60)+'ms';
   const cards=r.trail.filter(t=>t.stage===s).map(t=>`<div class="card ${who(t)}" tabindex="0" data-n="${t.n}"><b>${esc(t.move)}</b><small>${esc(t.made).slice(0,90)}</small></div>`).join('')+(r.open.filter(o=>o.stage===s).map(o=>`<div class="card hold pulse" tabindex="0"><b>waiting: ${esc(o.move)}</b><small>${esc(o.question).slice(0,90)}</small></div>`).join(''));
   row.innerHTML=`<div class="name">${s}</div><div class="cards">${cards||'<small style="color:var(--soft)">&mdash;</small>'}</div>`;L.append(row)});st.append(L)}
 else{const T=document.createElement('div');T.className='tape';const n=Math.max(r.trail.length,1),W=st.clientWidth-130;let h='<div class="lane"></div><div class="fill"></div>';
   r.trail.forEach((t,i)=>{const x=40+(i+.5)*W/n;h+=`<div class="tick ${who(t)}" tabindex="0" data-n="${t.n}" style="left:${x}px" aria-label="${esc(t.move)}"></div><div class="mlab" style="left:${x}px">${esc(t.move)}</div>`});
   let last=null;r.trail.forEach((t,i)=>{if(t.stage!==last){h+=`<div class="slab" style="left:${40+(i+.5)*W/n}px">${esc(t.stage)}</div>`;last=t.stage}});
   if(r.open.length)h+=`<div class="tick hold pulse" tabindex="0" style="left:${40+W+30}px" aria-label="waiting"></div>`;T.innerHTML=h;st.append(T);requestAnimationFrame(()=>{T.querySelector('.fill').style.width=(40+W)+'px'})}
 st.querySelectorAll('[data-n]').forEach(e=>{const t=r.trail[e.dataset.n-1];const go=()=>{side(r,t);click()};e.onmouseenter=go;e.onfocus=go;e.onclick=go});side(r,null)}
function setView(v){view=v;localStorage.setItem('refine-view',v);$('#vLadder').setAttribute('aria-pressed',v==='ladder');$('#vTape').setAttribute('aria-pressed',v==='tape');draw()}
$('#vLadder').onclick=()=>setView('ladder');$('#vTape').onclick=()=>setView('tape');
$('#snd').onclick=()=>{sound=!sound;localStorage.setItem('refine-sound',sound?'on':'off');$('#snd').textContent=sound?'Sound on':'Sound off';$('#snd').setAttribute('aria-pressed',sound)};
runs();$('#snd').textContent=sound?'Sound on':'Sound off';$('#snd').setAttribute('aria-pressed',sound);setView(view);
</script></body></html>
"""

if __name__ == "__main__":
    main()
