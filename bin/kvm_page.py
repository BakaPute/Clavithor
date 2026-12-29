"""La page web de l'IPKVM (en .py pour être livrée avec le reste du programme)."""

PAGE = r"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><title>Clavithor KVM</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{--bg:#07080b;--card:#13161c;--line:#2b3040;--txt:#e6ebf5;--sub:#858fa3;--acc:#33cce6}
*{box-sizing:border-box}html,body{margin:0;height:100%;background:var(--bg);color:var(--txt);font:15px system-ui,sans-serif}
button,select,input,textarea{font:inherit;color:var(--txt);background:var(--card);border:1px solid var(--line);border-radius:10px;padding:8px 12px}
button{cursor:pointer}button:hover,button.on{border-color:var(--acc)}
[hidden]{display:none!important}
#login{height:100%;display:grid;place-content:center;justify-items:center;gap:14px;text-align:center}
#login h2{margin:0}#login button{width:260px}
#code{font-size:34px;letter-spacing:10px;text-indent:10px;text-align:center;width:260px}
#app{height:100%;display:flex;flex-direction:column}
header{display:flex;gap:8px;padding:8px;align-items:center;flex-wrap:wrap;border-bottom:1px solid var(--line)}
header b{margin-right:8px}#status{color:var(--sub);margin-left:auto}
main{flex:1;display:flex;min-height:0;min-width:0}
#screens{flex:1;display:flex;flex-direction:column;gap:2px;padding:8px;min-width:0;min-height:0}
#screens video{background:#000;width:100%;min-width:0;min-height:0;object-fit:contain;outline:1px solid var(--line);touch-action:none;cursor:crosshair}
#top{flex:var(--a,.64) 1 0}#bottom{flex:var(--b,.36) 1 0}
#split{flex:none;height:10px;border-radius:5px;background:var(--line);cursor:row-resize;touch-action:none}
#split:hover{background:var(--acc)}
#screens.side #split{height:auto;width:10px;cursor:col-resize}
#screens.side{flex-direction:row}
#screens.side video{height:100%}
#cursor{position:fixed;width:14px;height:14px;margin:-7px 0 0 -7px;border-radius:50%;background:#fff;border:2px solid #000;box-shadow:0 0 0 1px #fff;pointer-events:none;z-index:9}
body{overflow:hidden}
#panel{width:320px;flex:none;border-left:1px solid var(--line);padding:10px;overflow:auto;display:flex;flex-direction:column;gap:8px}
#panel h3{margin:8px 0 0;font-size:13px;color:var(--sub);text-transform:uppercase}
textarea{width:100%;height:110px;resize:vertical}
#drop{border:2px dashed var(--line);border-radius:12px;padding:18px;text-align:center;color:var(--sub);cursor:pointer}
#drop.over{border-color:var(--acc);color:var(--txt)}
#files a{display:block;color:var(--acc);text-decoration:none;padding:3px 0;word-break:break-all}
#app:fullscreen{background:var(--bg)}
@media(max-width:800px){main{flex-direction:column;overflow:auto}#panel{width:auto;border-left:0}#screens{min-height:70vh}}
</style></head><body>
<form id="login">
  <h2>Clavithor KVM</h2><div>Tape le code affiché sur l'écran du bas de la Thor</div>
  <input id="code" inputmode="numeric" maxlength="6" autocomplete="one-time-code" autofocus>
  <button>Entrer</button><div id="loginError" style="color:#f2736a"></div>
</form>
<div id="app" hidden>
  <header>
    <b>Clavithor KVM</b>
    <button id="capture">Capturer la souris</button>
    <label title="Pour viser dans un jeu : le curseur n'est alors pas dessiné ici"><input type="checkbox" id="relative"> Souris de jeu</label>
    <button id="sound">Activer le son</button>
    <select id="view"><option value="both">Les deux écrans</option><option value="top">Écran du haut seul</option><option value="bottom">Écran du bas seul</option></select>
    <button id="layout">Écrans côte à côte</button>
    <button id="full">Plein écran</button>
    <select id="codec"><option value="h264">Vidéo : matérielle</option><option value="vp8">Vidéo : compatible</option></select>
    <button id="again">Reconnecter</button>
    <button id="bench" title="Essaie plusieurs réglages de capture (30 s)">Mesurer</button>
    <button data-combo="1" title="Menu Steam (Ctrl+1)">Menu Steam</button>
    <button data-combo="2" title="Menu rapide (Ctrl+2)">Menu rapide</button>
    <button data-combo="tab">Alt+Tab</button>
    <button data-combo="meta">Win</button>
    <button id="quit" title="Ferme le contrôle à distance sur la Thor">Arrêter l'IPKVM</button>
    <span id="status">Connexion…</span><pre id="report" hidden style="width:100%;margin:0;user-select:text"></pre><span id="stats" style="color:var(--sub);width:100%;font-size:12px"></span>
  </header>
  <main>
    <div id="screens">
      <video id="top" autoplay playsinline muted></video>
      <div id="split" title="Glisse pour changer la taille des écrans"></div>
      <video id="bottom" autoplay playsinline muted></video>
      <audio id="audio" autoplay></audio>
      <div id="cursor" hidden></div>
    </div>
    <aside id="panel">
      <h3>Texte</h3>
      <textarea id="text" placeholder="Colle ou écris ici"></textarea>
      <button id="type">Taper sur la Thor</button>
      <button id="copy">Copier dans le presse-papiers de la Thor</button>
      <button id="fetch">Récupérer le presse-papiers de la Thor</button>
      <h3>Fichiers</h3>
      <div id="drop">Glisse des fichiers ici<br>ou clique pour choisir</div>
      <input id="pick" type="file" multiple hidden>
      <div id="progress"></div>
      <div id="files"></div>
    </aside>
  </main>
</div>
<script>
"use strict";
const $ = id => document.getElementById(id);
const api = (path, body) => fetch(path, body === undefined ? {} :
  {method: "POST", headers: {"X-KVM": "1", "Content-Type": "application/json"}, body: JSON.stringify(body)})
  .then(async r => { const j = await r.json(); if (!r.ok) throw new Error(j.error || r.status); return j; });
const status = t => { $("status").textContent = t; };

/* Touches : position physique du navigateur -> code Linux (la disposition française reste celle de la Thor). */
const KEYS = {Escape:1,Digit1:2,Digit2:3,Digit3:4,Digit4:5,Digit5:6,Digit6:7,Digit7:8,Digit8:9,Digit9:10,Digit0:11,Minus:12,Equal:13,
Backspace:14,Tab:15,KeyQ:16,KeyW:17,KeyE:18,KeyR:19,KeyT:20,KeyY:21,KeyU:22,KeyI:23,KeyO:24,KeyP:25,BracketLeft:26,BracketRight:27,Enter:28,
ControlLeft:29,KeyA:30,KeyS:31,KeyD:32,KeyF:33,KeyG:34,KeyH:35,KeyJ:36,KeyK:37,KeyL:38,Semicolon:39,Quote:40,Backquote:41,ShiftLeft:42,
Backslash:43,KeyZ:44,KeyX:45,KeyC:46,KeyV:47,KeyB:48,KeyN:49,KeyM:50,Comma:51,Period:52,Slash:53,ShiftRight:54,NumpadMultiply:55,AltLeft:56,
Space:57,CapsLock:58,F1:59,F2:60,F3:61,F4:62,F5:63,F6:64,F7:65,F8:66,F9:67,F10:68,NumLock:69,ScrollLock:70,Numpad7:71,Numpad8:72,Numpad9:73,
NumpadSubtract:74,Numpad4:75,Numpad5:76,Numpad6:77,NumpadAdd:78,Numpad1:79,Numpad2:80,Numpad3:81,Numpad0:82,NumpadDecimal:83,IntlBackslash:86,
F11:87,F12:88,NumpadEnter:96,ControlRight:97,NumpadDivide:98,PrintScreen:99,AltRight:100,Home:102,ArrowUp:103,PageUp:104,ArrowLeft:105,
ArrowRight:106,End:107,ArrowDown:108,PageDown:109,Insert:110,Delete:111,Pause:119,MetaLeft:125,MetaRight:126,ContextMenu:127};

let pc = null, channel = null, desktop = false, direct = false, held = new Set(), retry = null;
const send = m => { if (channel && channel.readyState === "open") channel.send(JSON.stringify(m)); };

async function connect() {
  clearTimeout(retry);
  if (pc) pc.close();
  status("Connexion…");
  const peer = pc = new RTCPeerConnection();
  const offer = await api("/api/offer", {codec: $("codec").value, view: $("view").value});
  if (peer !== pc) return;
  desktop = offer.desktop;
  direct = offer.direct;
  if (offer.best === "vp8") $("codec").value = "vp8";
  const names = offer.tracks.slice();
  const videos = names.filter(n => n !== "audio");
  let v = 0;
  const byMid = {};
  peer.ontrack = e => {
    const index = peer.getTransceivers().indexOf(e.transceiver);
    const name = names[index];
    if (!name) return;
    $(name).srcObject = new MediaStream([e.track]);
    if (e.receiver.jitterBufferTarget !== undefined) e.receiver.jitterBufferTarget = 0;
  };
  applyView(videos);
  peer.ondatachannel = e => {
    channel = e.channel;
    channel.onopen = () => status(desktop ? "Connecté · mode bureau" : "Connecté · mode jeu");
  };
  peer.onconnectionstatechange = () => {
    if (peer !== pc) return;
    if (["failed", "disconnected", "closed"].includes(peer.connectionState)) {
      status("Déconnecté, nouvel essai…"); retry = setTimeout(() => connect().catch(fail), 2500);
    }
  };
  await peer.setRemoteDescription({type: "offer", sdp: offer.sdp});
  await peer.setLocalDescription(await peer.createAnswer());
  await new Promise(done => {
    if (peer.iceGatheringState === "complete") return done();
    peer.onicegatheringstatechange = () => peer.iceGatheringState === "complete" && done();
    setTimeout(done, 2000);
  });
  await api("/api/answer", {sdp: peer.localDescription.sdp});
  /* pas une seule image en vidéo matérielle : passer à la vidéo compatible */
  if ($("codec").value === "h264") setTimeout(() => {
    if (peer === pc && peer.connectionState === "connected" && !$("top").videoWidth && !$("bottom").videoWidth) {
      $("codec").value = "vp8"; connect().catch(fail);
    }
  }, 9000);
}
const fail = e => {
  if (/Code demandé/.test(e.message)) return showLogin();
  if (e instanceof TypeError) {  /* la Thor ne répond pas : changement de mode, on patiente */
    status("La Thor ne répond pas, nouvel essai…"); clearTimeout(retry); retry = setTimeout(() => connect().catch(fail), 2500);
  } else status(e.message);
};

function showLogin() { $("app").hidden = true; $("login").hidden = false; }
function start() { $("login").hidden = true; $("app").hidden = false; refreshFiles(); connect().catch(fail); }
$("login").onsubmit = e => {
  e.preventDefault();
  api("/api/login", {code: $("code").value.trim()}).then(start, x => { $("loginError").textContent = x.message; });
};
api("/api/files").then(start, showLogin);

/* Mesures : images par seconde lues sur la Thor, envoyées, puis affichées ici */
setInterval(async () => {
  if ($("app").hidden || !pc || pc.connectionState !== "connected") return;
  try {
    const s = await api("/api/stats"), got = [];
    (await pc.getStats()).forEach(r => r.type === "inbound-rtp" && r.kind === "video" &&
      got.push((r.frameWidth > 1000 ? "haut " : "bas ") + (r.framesPerSecond || 0)));
    const list = prefix => ["top", "bottom"].filter(n => prefix + n in s.rates)
      .map(n => (n === "top" ? "haut " : "bas ") + s.rates[prefix + n]).join(", ") || "0";
    $("stats").textContent = "Images/s · capture : " + list("capture_") + " · envoi : " + list("envoi_") +
      " · reçu : " + got.join(", ") + (s.pointer ? " · pointeur : " + s.pointer : (direct ? "" : " · pointeur relatif"));
  } catch {}
}, 3000);

/* Clavier */
const typingHere = () => ["TEXTAREA", "INPUT", "SELECT"].includes(document.activeElement.tagName);
function onKey(e, down) {
  if ($("app").hidden || typingHere()) return;
  const code = KEYS[e.code];
  if (!code) return;
  e.preventDefault();
  if (down) { held.add(code); } else { held.delete(code); }
  send({t: "k", c: code, d: down ? 1 : 0});
}
addEventListener("keydown", e => onKey(e, true));
addEventListener("keyup", e => onKey(e, false));
const releaseAll = () => { held.clear(); send({t: "release"}); };
addEventListener("blur", releaseAll);
document.addEventListener("visibilitychange", () => document.hidden && releaseAll());
document.querySelectorAll("header button").forEach(b => b.addEventListener("mouseup", () => b.blur()));
document.querySelectorAll("[data-combo]").forEach(b => b.onclick = () => {
  const combo = {1: [29, 2], 2: [29, 3], tab: [56, 15], meta: [125]}[b.dataset.combo];
  combo.forEach(c => send({t: "k", c, d: 1}));
  setTimeout(() => combo.slice().reverse().forEach(c => send({t: "k", c, d: 0})), 60);
});

/* Position dans l'image, bandes noires déduites */
function inside(video, e) {
  const r = video.getBoundingClientRect(), vw = video.videoWidth || 16, vh = video.videoHeight || 9;
  const s = Math.min(r.width / vw, r.height / vh);
  return {x: Math.min(1, Math.max(0, (e.clientX - r.left - (r.width - vw * s) / 2) / (vw * s))),
          y: Math.min(1, Math.max(0, (e.clientY - r.top - (r.height - vh * s) / 2) / (vh * s)))};
}

/* Écran du haut. Pointeur direct : la Thor place son curseur où est le tien.
   Souris capturée : un curseur est dessiné ici (la vidéo de gamescope n'en contient pas).
   « Souris de jeu » : mouvements relatifs, pour viser dans un jeu. */
const top_ = $("top");
const locked = () => document.pointerLockElement === top_;
const relative = () => !direct || (locked() && $("relative").checked);
const spot = {x: 0.5, y: 0.5};
const clamp = v => Math.min(1, Math.max(0, v));
function box(video) {  /* le rectangle réellement occupé par l'image */
  const r = video.getBoundingClientRect(), vw = video.videoWidth || 16, vh = video.videoHeight || 9;
  const s = Math.min(r.width / vw, r.height / vh);
  return {x: r.left + (r.width - vw * s) / 2, y: r.top + (r.height - vh * s) / 2, w: vw * s, h: vh * s};
}
function drawCursor() {
  const show = locked() && !relative(), c = $("cursor");
  c.hidden = !show;
  if (!show) return;
  const b = box(top_);
  c.style.left = b.x + spot.x * b.w + "px"; c.style.top = b.y + spot.y * b.h + "px";
}
$("capture").onclick = () => top_.requestPointerLock();
document.addEventListener("pointerlockchange", () => {
  $("capture").classList.toggle("on", locked());
  status(locked() ? "Souris capturée · Échap (maintenu) pour la libérer" : "Connecté");
  if (!locked()) releaseAll();
  drawCursor();
});
let wheelX = 0, wheelY = 0;
top_.addEventListener("pointermove", e => {
  if (relative()) return send({t: "m", dx: Math.round(e.movementX), dy: Math.round(e.movementY)});
  if (locked()) {
    const b = box(top_);
    spot.x = clamp(spot.x + e.movementX / b.w); spot.y = clamp(spot.y + e.movementY / b.h);
  } else Object.assign(spot, inside(top_, e));
  send({t: "a", ...spot});
  drawCursor();
});
for (const [type, d] of [["pointerdown", 1], ["pointerup", 0]]) top_.addEventListener(type, e => {
  e.preventDefault();
  document.activeElement.blur();
  if (d && !locked()) { top_.setPointerCapture(e.pointerId); Object.assign(spot, inside(top_, e)); }
  const abs = !relative();
  if (abs) send({t: "a", ...spot});
  send({t: "b", b: e.button, d, abs});
});
addEventListener("contextmenu", e => e.target.tagName === "VIDEO" && e.preventDefault());
addEventListener("wheel", e => {
  if (e.target.tagName !== "VIDEO") return;
  e.preventDefault();
  wheelX += e.deltaX; wheelY += e.deltaY;
  const dx = Math.trunc(wheelX / 80), dy = Math.trunc(wheelY / 80);
  if (dx || dy) { send({t: "w", dx, dy}); wheelX -= dx * 80; wheelY -= dy * 80; }
}, {passive: false});

/* Écran du bas : un clic est un toucher */
const bottom = $("bottom");
let touching = false;
bottom.addEventListener("pointerdown", e => { e.preventDefault(); document.activeElement.blur(); touching = true; bottom.setPointerCapture(e.pointerId); send({t: "touch", p: "down", ...inside(bottom, e)}); });
bottom.addEventListener("pointermove", e => touching && send({t: "touch", p: "move", ...inside(bottom, e)}));
for (const type of ["pointerup", "pointercancel"]) bottom.addEventListener(type, e => { if (touching) { touching = false; send({t: "touch", p: "up", ...inside(bottom, e)}); } });

/* Boutons */
$("sound").onclick = () => {
  const a = $("audio"); const on = !$("sound").classList.contains("on");
  a.muted = !on; if (on) a.play();
  $("sound").classList.toggle("on", on); $("sound").textContent = on ? "Couper le son" : "Activer le son";
};
$("audio").muted = true;
/* Disposition, retenue par ce navigateur */
const memory = {get: k => { try { return localStorage.getItem("kvm." + k); } catch { return null; } },
                set: (k, v) => { try { localStorage.setItem("kvm." + k, v); } catch {} }};
let shown = ["top", "bottom"];
function applyView(videos) {
  shown = videos || shown;
  const view = $("view").value;
  for (const name of ["top", "bottom"]) $(name).hidden = !shown.includes(name) || (view !== "both" && view !== name);
  $("split").hidden = $("top").hidden || $("bottom").hidden;
  drawCursor();
}
function setShare(a) {
  a = Math.min(0.9, Math.max(0.1, a));
  $("screens").style.setProperty("--a", a); $("screens").style.setProperty("--b", 1 - a);
  memory.set("share", a); drawCursor();
}
function setSide(on) {
  $("screens").classList.toggle("side", on); $("layout").classList.toggle("on", on);
  memory.set("side", on ? "1" : "0"); drawCursor();
}
$("view").value = memory.get("view") || "both";
$("view").onchange = () => { memory.set("view", $("view").value); $("view").blur(); applyView(); connect().catch(fail); };
$("layout").onclick = () => setSide(!$("screens").classList.contains("side"));
if (memory.get("side") === "1") setSide(true);
if (memory.get("share")) setShare(+memory.get("share"));
const split = $("split");
split.addEventListener("pointerdown", e => { e.preventDefault(); split.setPointerCapture(e.pointerId); });
split.addEventListener("pointermove", e => {
  if (!split.hasPointerCapture(e.pointerId)) return;
  const r = $("screens").getBoundingClientRect(), side = $("screens").classList.contains("side");
  setShare(side ? (e.clientX - r.left) / r.width : (e.clientY - r.top) / r.height);
});
split.addEventListener("dblclick", () => setShare(0.64));
$("quit").onclick = async () => {
  if (!confirm("Arrêter le contrôle à distance ? Il faudra le réactiver sur la Thor.")) return;
  await api("/api/quit", {}).catch(() => {});
  clearTimeout(retry); if (pc) { pc.close(); pc = null; }
  status("IPKVM arrêté");
};
const bye = () => pc && pc.connectionState === "connected" &&  /* pas une page remplacée par une autre */
  fetch("/api/bye", {method: "POST", keepalive: true, headers: {"X-KVM": "1"}, body: "{}"});
addEventListener("pagehide", bye);
/* onglet caché depuis une minute, son coupé : la Thor arrête de filmer */
let away = 0, paused = false;
document.addEventListener("visibilitychange", () => {
  clearTimeout(away);
  if (document.hidden) away = setTimeout(() => {
    if (!pc || !document.querySelector("audio").muted) return;
    bye(); pc.close(); pc = null; paused = true; clearTimeout(retry); status("En pause");
  }, 60000);
  else if (paused) { paused = false; connect().catch(fail); }
});
addEventListener("pageshow", e => e.persisted && connect().catch(fail));
addEventListener("resize", drawCursor);
$("full").onclick = async () => {
  if (document.fullscreenElement) return document.exitFullscreen();
  await $("app").requestFullscreen();
  if (navigator.keyboard && navigator.keyboard.lock) navigator.keyboard.lock().catch(() => {});  /* Alt+Tab, Échap… */
};
$("bench").onclick = async () => {
  status("Mesure en cours, 30 s : ne touche à rien");
  if (pc) { pc.close(); pc = null; }
  try {
    const r = await api("/api/bench", {});
    $("report").textContent = r.lines.join("\n"); $("report").hidden = false;
  } catch (e) { fail(e); }
  connect().catch(fail);
};
$("again").onclick = () => connect().catch(fail);
$("codec").onchange = () => connect().catch(fail);

/* Texte */
$("type").onclick = () => { status("Saisie en cours…"); api("/api/text", {text: $("text").value, type: true})
  .then(r => status(r.missed ? r.missed + " caractère(s) impossibles à taper" : "Texte tapé"), fail); };
$("copy").onclick = () => api("/api/text", {text: $("text").value}).then(r => status(r.ok ?
  "Copié sur la Thor" : "Presse-papiers indisponible en mode jeu : utilise « Taper »"), fail);
$("fetch").onclick = () => api("/api/clipboard").then(async r => {
  if (!r.ok) return status("Presse-papiers de la Thor illisible");
  $("text").value = r.text;
  try { await navigator.clipboard.writeText(r.text); status("Copié aussi sur ce PC"); }
  catch { status("Texte récupéré"); }
}, fail);

/* Fichiers */
async function refreshFiles() {
  const list = await api("/api/files");
  $("files").replaceChildren(...list.map(f => {
    const a = document.createElement("a");
    a.href = "/files/" + encodeURIComponent(f.name);
    a.textContent = f.name + " (" + (f.size < 1e6 ? Math.ceil(f.size / 1e3) + " Ko" : (f.size / 1e6).toFixed(1) + " Mo") + ")";
    return a;
  }));
}
function upload(file) {
  return new Promise((ok, no) => {
    const x = new XMLHttpRequest();
    x.open("POST", "/api/upload?name=" + encodeURIComponent(file.name));
    x.setRequestHeader("X-KVM", "1");
    x.upload.onprogress = e => { $("progress").textContent = file.name + " : " + Math.round(100 * e.loaded / e.total) + " %"; };
    x.onload = () => x.status === 200 ? ok() : no(new Error(JSON.parse(x.responseText).error));
    x.onerror = () => no(new Error("Envoi interrompu"));
    x.send(file);
  });
}
async function uploadAll(files) {
  try {
    for (const f of files) await upload(f);
    $("progress").textContent = "Envoyé dans Téléchargements/Clavithor";
  } catch (e) { $("progress").textContent = e.message; }
  refreshFiles();
}
$("drop").onclick = () => $("pick").click();
$("pick").onchange = () => uploadAll($("pick").files);
addEventListener("dragover", e => { e.preventDefault(); $("drop").classList.add("over"); });
addEventListener("dragleave", e => e.relatedTarget || $("drop").classList.remove("over"));
addEventListener("drop", e => { e.preventDefault(); $("drop").classList.remove("over"); uploadAll(e.dataTransfer.files); });
</script></body></html>
"""
