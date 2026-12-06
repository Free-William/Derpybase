// SPDX-License-Identifier: Apache-2.0
// The shared approval page. #r=<request>&m=<box mailbox> shows one request in plain words and signs it with the owner's passkey;
// #pair=<owner>&m=<mailbox> makes the passkey. One shared page for every owner: it keeps nothing, and each box keeps its owner's public key. Everything is rendered with textContent, so nothing in a request can run here.
"use strict";
const CONFIG = /*CONFIG*/{"rpId": "derpybase.org", "verbs": {}}/*END*/;

const $ = id => document.getElementById(id);
const enc = new TextEncoder();
const b64u = buf => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const unb64u = s => { if (!/^[A-Za-z0-9_-]*$/.test(s)) throw new Error("bad link"); s = s.replace(/-/g, "+").replace(/_/g, "/"); while (s.length % 4) s += "=";
  return Uint8Array.from(atob(s), c => c.charCodeAt(0)); };
const sha256 = async bytes => new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const FIELDS = ["by", "cmd", "box", "expires", "id", "issued", "owner", "params", "target", "v", "verb"].sort();

// one soft two-note chime when it's done, and a low one if refused (sound on, as the gamer check asks)
function chime(ok) { try { const a = new AudioContext(), t = a.currentTime;
  (ok ? [659.25, 987.77] : [220, 196]).forEach((f, i) => { const o = a.createOscillator(), g = a.createGain(); o.frequency.value = f; o.type = "sine";
    g.gain.setValueAtTime(0, t + i * .11); g.gain.linearRampToValueAtTime(.18, t + i * .11 + .02); g.gain.exponentialRampToValueAtTime(.001, t + i * .11 + .5);
    o.connect(g).connect(a.destination); o.start(t + i * .11); o.stop(t + i * .11 + .55); }); } catch (e) {} }

function words(req) {
  const v = CONFIG.verbs[req.verb]; if (!v) return null;
  let s = v.replace("{target}", req.target).replace("{box}", req.box);
  for (const [k, val] of Object.entries(req.params || {})) s = s.split("{p_" + k + "}").join(String(val));
  return s;
}
function fingerprint(d) { const v = new DataView(d.buffer); return [0, 1, 2, 3, 4, 5].map(i => String(v.getUint32(i * 4) % 100000).padStart(5, "0")).join(" "); }
function done(ok, text, extra) {
  const b = $("body"); b.replaceChildren(el("div", "done", ok ? "✓" : "✕"), el("p", "msg " + (ok ? "ok" : "bad"), text)); if (extra) b.append(extra); chime(ok);
}
function canonical(obj) { // the same canonical form as approvals.py: sorted keys, no spaces, ASCII only
  if (obj === null || typeof obj !== "object") return JSON.stringify(obj).replace(/[\u007f-￿]/g, c => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0"));
  if (Array.isArray(obj)) return "[" + obj.map(canonical).join(",") + "]";
  return "{" + Object.keys(obj).sort().map(k => canonical(k) + ":" + canonical(obj[k])).join(",") + "}";
}

async function approve(raw, mbox) {
  const text = new TextDecoder().decode(raw); const req = JSON.parse(text);
  if (Object.keys(req).sort().join() !== FIELDS.join() || canonical(req) !== text) throw new Error("this link isn't a well-formed request");
  const w = words(req); if (!w) throw new Error("unknown action: " + req.verb);
  const exp = new Date(req.expires);
  if (!(exp > new Date())) throw new Error("this request has expired");
  const b = $("body"); b.replaceChildren();
  if (!Array.isArray(req.cmd) || !req.cmd.length || !req.cmd.every(x => typeof x === "string" && x)) throw new Error("this request has no exact command");
  b.append(el("p", "what", w));
  b.append(el("p", "cmdlabel", "It runs exactly this, and nothing else:"));
  b.append(el("pre", "cmd", req.cmd.map(x => /^[A-Za-z0-9_@%+=:,./#-]+$/.test(x) ? x : JSON.stringify(x)).join(" ")));
  const dl = el("dl"); const add = (k, v) => dl.append(el("dt", null, k), el("dd", null, v));
  add("Box", req.box); add("Asked by", req.by); add("Expires", exp.toLocaleString([], {dateStyle: "medium", timeStyle: "short"}));
  b.append(dl);
  const det = el("details"); det.append(el("summary", null, "Exact details"), el("code", null, text)); b.append(det);
  const go = el("button", null, "Approve"), no = el("button", "ghost", "Not now"); b.append(go, no);
  no.onclick = () => done(false, "Not approved. Nothing was signed.");
  go.onclick = async () => {
    go.disabled = true; go.textContent = "Confirm with your PIN or fingerprint…";
    try {
      const cred = await navigator.credentials.get({publicKey: {challenge: await sha256(raw), rpId: CONFIG.rpId, userVerification: "required", timeout: 120000}});
      const token = {payload: b64u(raw), cred: cred.id, authData: b64u(cred.response.authenticatorData),
        clientData: b64u(cred.response.clientDataJSON), sig: b64u(cred.response.signature)};
      const s = "derpy-approval:" + b64u(enc.encode(JSON.stringify(token)));
      let sent = false; try { sent = (await fetch("inbox.php?m=" + encodeURIComponent(mbox), {method: "POST", headers: {"Content-Type": "text/plain"}, body: s})).ok; } catch (e) {}
      const copy = el("button", "ghost", "Copy approval"); copy.onclick = () => navigator.clipboard.writeText(s).then(() => copy.textContent = "Copied");
      done(true, sent ? "Approved and delivered. The box will pick it up within a minute." : "Approved. Delivery failed, so copy it and paste it into the chat.", copy);
    } catch (e) { done(false, "Not signed: " + e.message); }
  };
}

async function enroll(owner, mbox) {
  const b = $("body"); b.replaceChildren(el("p", "what", "Make this phone's approval key"),
    el("p", null, "Your phone keeps the key in its secure chip and asks for your PIN or fingerprint each time. No agent can use it."));
  const go = el("button", null, "Create passkey"); b.append(go);
  go.onclick = async () => {
    go.disabled = true;
    try {
      const cred = await navigator.credentials.create({publicKey: {rp: {id: CONFIG.rpId, name: "DERPYBase approvals"},
        user: {id: crypto.getRandomValues(new Uint8Array(16)), name: owner, displayName: owner + " (DERPYBase approvals)"},
        challenge: crypto.getRandomValues(new Uint8Array(32)), pubKeyCredParams: [{type: "public-key", alg: -7}],
        authenticatorSelection: {residentKey: "required", userVerification: "required"}, attestation: "none", timeout: 120000}});
      if (cred.response.getPublicKeyAlgorithm() !== -7) throw new Error("this phone made a key type the boxes can't check");
      const spki = new Uint8Array(cred.response.getPublicKey());
      const HEAD = "3059301306072a8648ce3d020106082a8648ce3d030107034200";   // the fixed SPKI header of an uncompressed P-256 key
      if (spki.length !== 91 || Array.from(spki.slice(0, 26), x => x.toString(16).padStart(2, "0")).join("") !== HEAD) throw new Error("this phone made a key the boxes can't read");
      const pub = spki.slice(26);
      const e = JSON.stringify({owner, cred: cred.id, pub: b64u(pub)});
      let sent = false; try { sent = (await fetch("inbox.php?enroll=1&m=" + encodeURIComponent(mbox), {method: "POST", headers: {"Content-Type": "text/plain"}, body: e})).ok; } catch (x) {}
      const fp = el("p", "fp", fingerprint(await sha256(pub)));
      const box = el("div"); box.append(el("p", null, "Your key's fingerprint. Check that the box posts the same six groups in the chat:"), fp);
      if (!sent) { const c = el("button", "ghost", "Copy enrolment"); c.onclick = () => navigator.clipboard.writeText(e).then(() => c.textContent = "Copied"); box.append(c); }
      done(true, sent ? "Passkey made and sent." : "Passkey made. Sending failed, so copy it and paste it into the chat.", box);
    } catch (x) { done(false, "No key made: " + x.message); }
  };
}

(async () => {
  try {
    if (!window.PublicKeyCredential) throw new Error("this browser has no passkeys");
    const q = new URLSearchParams(location.hash.slice(1)), m = q.get("m") || "";
    if (!/^[0-9a-f]{32}$/.test(m)) throw new Error("this link has no box mailbox");
    if (q.has("pair")) { const o = q.get("pair"); if (!/^[a-z0-9-]{1,40}$/.test(o)) throw new Error("bad owner name"); return enroll(o, m); }
    if (q.has("r")) return await approve(unb64u(q.get("r")), m);
    $("body").textContent = "Nothing to approve. Open the link an agent posted.";
  } catch (e) { done(false, e.message); }
})();
