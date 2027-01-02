"""Rejects gallery: one card per stage-2 idea we turned down (rows/stage2/ideas.csv, verdict=rejected).
Each card shows a small animated mock of what it would have looked like, the idea in one line, and why it was rejected;
ideas whose reason is something you can hear carry a short clip (rejects/<kind>.mp4, made by tools/reject_audio.js).
Writes rejects/index.html. The mocks are drawn by kind (lootbox, slot, streak, loud, hit, critic, cats, vr)."""
import csv, html, os, pathlib
HERE = pathlib.Path(__file__).resolve().parent.parent
MOCK = {
 'lootbox': '<div class="m-box"><div class="lid"></div><div class="body">?</div><div class="burst">RARE PRESET!</div></div>',
 'slot': '<div class="m-slot"><div class="knob"><i></i></div><div class="reels"><span>7</span><span>🍒</span><span>Hz</span></div></div>',
 'streak': '<div class="m-streak"><div class="flame"></div><b>Day 0</b><small>You missed a day. The flame is sad.</small></div>',
 'loud': '<div class="m-loud"><div><span>Song A</span><i style="--w:96%"></i></div><div><span>Song B</span><i style="--w:91%"></i></div><div><span>Yours</span><i style="--w:40%"></i></div></div>',
 'hit': '<div class="m-hit"><button>MAKE IT A HIT</button><div class="spin"></div></div>',
 'critic': '<div class="m-critic"><div class="clip"><i></i><i></i></div><div class="bub">That knob? Really?</div></div>',
 'cats': '<div class="m-cats"><span>Meow</span><span>Meow</span><span>Mrrp</span><span>Meow</span></div>',
 'vr': '<div class="m-vr"><div class="floor"><i></i><i></i><i></i><i></i><i></i><i></i></div></div>',
}
CSS = '''body{margin:0;background:#0d0f1e;color:#e8eaf8;font:14px/1.4 system-ui,sans-serif}
h1{font-size:20px;margin:18px 22px 2px} .sub{color:#8a90b8;margin:0 22px 14px}
.g{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;padding:0 22px 22px}
.c{background:#161a2e;border:1px solid #262b48;border-radius:12px;overflow:hidden}
.st{height:150px;display:grid;place-items:center;background:#10132a;position:relative;overflow:hidden}
.c h2{font-size:15px;margin:10px 12px 2px} .c p{margin:2px 12px 10px;color:#b8bdd9;font-size:13px} .c p.why{color:#ffd166}
.c .no{position:absolute;top:8px;right:8px;background:#ff5fa2;color:#fff;font-weight:800;font-size:11px;padding:2px 8px;border-radius:9px;transform:rotate(6deg)}
.c audio,.c video{width:calc(100% - 24px);margin:0 12px 10px;height:32px}
.m-box{position:relative;width:90px;height:80px;animation:shake 1.2s infinite} .m-box .body{position:absolute;bottom:0;width:90px;height:56px;background:#7b5cff;border-radius:6px;display:grid;place-items:center;font:800 28px system-ui}
.m-box .lid{position:absolute;top:10px;width:100px;left:-5px;height:16px;background:#9d86ff;border-radius:4px;animation:lid 2.4s infinite}
.m-box .burst{position:absolute;top:-34px;left:-30px;width:150px;text-align:center;font-weight:900;color:#ffd166;opacity:0;animation:burst 2.4s infinite}
@keyframes shake{0%,100%{transform:rotate(0)}25%{transform:rotate(-4deg)}75%{transform:rotate(4deg)}} @keyframes lid{0%,60%{transform:none}70%,100%{transform:translateY(-22px) rotate(-14deg)}} @keyframes burst{0%,65%{opacity:0}75%,100%{opacity:1}}
.m-slot{display:flex;gap:14px;align-items:center} .m-slot .knob{width:60px;height:60px;border-radius:50%;border:4px solid #38e1c4;position:relative;animation:spin .35s linear infinite} .m-slot .knob i{position:absolute;left:26px;top:4px;width:4px;height:20px;background:#fff;border-radius:2px}
.m-slot .reels{display:flex;gap:4px} .m-slot .reels span{width:30px;height:40px;background:#fff;color:#111;display:grid;place-items:center;font-weight:800;border-radius:4px;animation:reel .2s steps(2) infinite}
@keyframes spin{to{transform:rotate(360deg)}} @keyframes reel{50%{transform:translateY(-6px)}}
.m-streak{text-align:center} .m-streak .flame{width:40px;height:60px;margin:0 auto 6px;background:radial-gradient(circle at 50% 70%,#ffd166,#ff5f1f 60%,transparent 62%);border-radius:50% 50% 45% 45%;animation:die 2.6s infinite} .m-streak small{display:block;color:#8a90b8;font-size:11px}
@keyframes die{0%{transform:scale(1);opacity:1}80%,100%{transform:scale(.2) translateY(20px);opacity:.1}}
.m-loud{width:80%} .m-loud div{display:flex;gap:6px;align-items:center;margin:6px 0} .m-loud span{width:50px;font-size:11px;color:#8a90b8} .m-loud i{display:block;height:14px;width:var(--w);background:linear-gradient(90deg,#38e1c4,#ff5fa2);border-radius:3px;animation:pump .5s infinite alternate}
@keyframes pump{to{filter:brightness(1.5)}}
.m-hit{display:grid;place-items:center;gap:10px} .m-hit button{background:linear-gradient(#ffd166,#ff9f1c);border:0;border-radius:30px;padding:12px 18px;font:900 14px system-ui;color:#3a2200;box-shadow:0 0 22px #ffd166;animation:pulse 1s infinite}
.m-hit .spin{width:20px;height:20px;border:3px solid #444a77;border-top-color:#fff;border-radius:50%;animation:spin 1s linear infinite} @keyframes pulse{50%{transform:scale(1.07)}}
.m-critic{display:flex;align-items:flex-end;gap:6px} .m-critic .clip{width:54px;height:54px;border-radius:50%;background:#ffd166;display:flex;gap:10px;justify-content:center;align-items:center;animation:bob 1s infinite alternate}.m-critic .clip i{width:8px;height:12px;background:#111;border-radius:4px} .m-critic .bub{background:#fff;color:#111;padding:8px 10px;border-radius:12px 12px 12px 2px;font-weight:700;margin-bottom:40px}
@keyframes bob{to{transform:translateY(-8px) rotate(-8deg)}}
.m-cats{display:grid;grid-template-columns:repeat(2,90px);gap:6px} .m-cats span{background:#22274a;border-radius:8px;padding:10px;text-align:center;font-weight:800;color:#ffd166;animation:pulse 1.2s infinite} .m-cats span:nth-child(2n){animation-delay:.3s}
.m-vr{perspective:300px;width:100%;height:100%;display:grid;place-items:center} .m-vr .floor{width:220px;height:120px;background:repeating-linear-gradient(90deg,#22274a 0 28px,#1a1e38 28px 36px);transform:rotateX(62deg);animation:walk 4s infinite alternate;display:flex;gap:18px;justify-content:center;align-items:center}
.m-vr i{width:8px;height:8px;border-radius:50%;background:#38e1c4} @keyframes walk{to{transform:rotateX(62deg) rotateZ(12deg) translateY(30px)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}'''
def main():
    rows = [r for r in csv.DictReader(open(HERE / 'rows/stage2/ideas.csv', newline='')) if r['verdict'] == 'rejected']
    cards = []
    for r in rows:
        kind = r['visual'].split(':', 1)[1] if r['visual'].startswith('rejects:') else ''
        snd = ''
        if r['audio']:
            name = os.path.basename(r['audio'])
            if (HERE / 'rejects' / name).exists(): snd = f'<video controls preload="none" src="{html.escape(name)}"></video>'
        cards.append(f'<div class="c" data-idea="{html.escape(r["idea"])}"><div class="st">{MOCK.get(kind, "")}<span class="no">REJECTED</span></div>'
                     f'<h2>{html.escape(r["name"])}</h2><p>{html.escape(r["what_it_does"])}</p><p class="why">{html.escape(r["reason"])}</p>{snd}</div>')
    page = (f'<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>Groovy ride: ideas we turned down</title><style>{CSS}</style>'
            f'<h1>Ideas we turned down</h1><p class="sub">Stage 2 of the Groovy ride: {len(rows)} rejected ideas from rows/stage2/ideas.csv, each with what it would have looked like and why.</p>'
            f'<div class="g">{"".join(cards)}</div></html>')
    out = HERE / 'rejects' / 'index.html'; out.write_text(page); print(out)
if __name__ == '__main__': main()
