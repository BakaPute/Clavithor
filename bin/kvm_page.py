"""La page web de l'IPKVM (en .py pour être livrée avec le reste du programme)."""

PAGE = r"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><title>Clavithor KVM</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{--bg:#0b0d12;--bar:#11141b;--card:#171b24;--hover:#1f2531;--line:#262c3a;--txt:#e8ecf4;--sub:#8b94a8;--acc:#3fcbe4;--ok:#43d18a;--wait:#f0b44c;--bad:#f2736a}
*{box-sizing:border-box}html,body{margin:0;height:100%;overflow:hidden;background:var(--bg);color:var(--txt);font:14px/1.4 system-ui,"Segoe UI",sans-serif}
[hidden]{display:none!important}
button,select,input,textarea{font:inherit;color:inherit;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:7px 12px}
button{cursor:pointer;display:inline-flex;align-items:center;justify-content:center;gap:7px;transition:background .12s,border-color .12s}
button:hover{background:var(--hover)}
:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.i{width:18px;height:18px;flex:none;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.primary{background:var(--acc);border-color:var(--acc);color:#04222a;font-weight:600}.primary:hover{background:#63d8ee}
.danger{color:var(--bad)}.danger:hover{border-color:var(--bad)}

#login{height:100%;display:grid;place-items:center;padding:16px}
#login .card{width:340px;max-width:100%;display:grid;gap:14px;text-align:center;padding:32px 28px;background:var(--bar);border:1px solid var(--line);border-radius:18px;box-shadow:0 24px 60px #0008}
#login .i{width:44px;height:44px;margin:auto;color:var(--acc)}
#login h1{margin:0;font-size:22px}#login p{margin:0;color:var(--sub)}
#code{width:100%;font:600 30px/1.2 ui-monospace,Consolas,monospace;letter-spacing:10px;text-indent:10px;text-align:center;padding:12px}
#login button{padding:11px}#loginError{color:var(--bad);min-height:1.4em}

#app{height:100%;display:flex;flex-direction:column;background:var(--bg)}
header{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:12px;height:56px;flex:none;padding:0 12px;background:var(--bar);border-bottom:1px solid var(--line)}
.brand{display:flex;align-items:center;gap:10px;min-width:0;white-space:nowrap}
.brand>.i{color:var(--acc);width:22px;height:22px}.brand b{font-size:15px}
#status{display:flex;align-items:center;gap:7px;color:var(--sub);font-size:12.5px;padding:3px 10px;border:1px solid var(--line);border-radius:99px;overflow:hidden;text-overflow:ellipsis;min-width:0}
#status::before{content:"";width:7px;height:7px;flex:none;border-radius:50%;background:var(--wait)}
#status[data-state=ok]::before{background:var(--ok)}#status[data-state=off]::before{background:var(--bad)}
.seg{display:inline-flex;gap:2px;padding:3px;background:var(--bg);border:1px solid var(--line);border-radius:10px}
.seg button{border:0;background:none;color:var(--sub);padding:5px 14px;border-radius:7px}
.seg button:hover{color:var(--txt)}.seg button.on{background:var(--hover);color:var(--txt);box-shadow:0 1px 3px #0006}
.tools{display:flex;justify-content:flex-end;align-items:center;gap:2px}
.tools button{white-space:nowrap;height:36px}#full .label{display:none}
.tools>button,.pop>button{background:none;border-color:transparent}
.tools>button:hover,.pop>button:hover{background:var(--hover)}
.tools button.on{color:var(--acc);background:#3fcbe41c}
.pop{position:relative}
.menu{position:absolute;top:calc(100% + 10px);right:0;z-index:20;width:264px;padding:8px;display:grid;gap:4px;background:var(--card);border:1px solid var(--line);border-radius:12px;box-shadow:0 16px 40px #000a}
.menu button{background:none;border-color:transparent;justify-content:space-between}.menu button:hover{background:var(--hover)}
.menu kbd{color:var(--sub);font:12px ui-monospace,Consolas,monospace}
.row{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:5px 12px}
.row select{padding:4px 8px;background:var(--bg)}
.menu .seg{justify-content:stretch}.menu .seg button{flex:1;justify-content:center}
.menu hr{width:100%;border:0;border-top:1px solid var(--line);margin:4px 0}
input[type=checkbox]{appearance:none;width:34px;height:20px;margin:0;padding:0;border-radius:99px;background:var(--bg);position:relative;cursor:pointer;flex:none}
input[type=checkbox]::after{content:"";position:absolute;top:2px;left:2px;width:14px;height:14px;border-radius:50%;background:var(--sub);transition:left .12s}
input[type=checkbox]:checked{background:var(--acc);border-color:var(--acc)}input[type=checkbox]:checked::after{left:16px;background:#fff}

main{flex:1;display:flex;min-height:0;min-width:0}
#stage{flex:1;position:relative;display:flex;min-width:0;min-height:0}
#screens{flex:1;display:flex;flex-direction:column;padding:12px;min-width:0;min-height:0}
#screens video{width:100%;min-width:0;min-height:0;object-fit:contain;touch-action:none;cursor:crosshair}
#top{flex:var(--a,.64) 1 0}#bottom{flex:var(--b,.36) 1 0}
#screens.single video{flex:1 1 0}
#split{flex:none;height:14px;display:grid;place-items:center;cursor:row-resize;touch-action:none}
#split::after{content:"";width:56px;height:4px;border-radius:4px;background:var(--line);transition:background .12s,width .12s}
#split:hover::after{background:var(--acc);width:90px}
#screens.side{flex-direction:row}#screens.side video{height:100%}
#screens.side #split{height:auto;width:14px;cursor:col-resize}
#screens.side #split::after{width:4px;height:56px}#screens.side #split:hover::after{height:90px}
#stats{position:absolute;left:12px;bottom:10px;max-width:calc(100% - 24px);padding:5px 10px;border-radius:8px;background:#000c;color:var(--sub);font:12px ui-monospace,Consolas,monospace;pointer-events:none}
#toast{position:fixed;left:50%;bottom:22px;transform:translateX(-50%);z-index:30;max-width:90%;padding:9px 16px;border-radius:99px;background:var(--hover);border:1px solid var(--line);box-shadow:0 8px 24px #0009;pointer-events:none}
#cursor{position:fixed;width:14px;height:14px;margin:-7px 0 0 -7px;border-radius:50%;background:#fff;border:2px solid #000;box-shadow:0 0 0 1px #fff;pointer-events:none;z-index:9}

#panel{width:300px;flex:none;display:flex;flex-direction:column;gap:10px;padding:12px;background:var(--bar);border-left:1px solid var(--line);overflow:auto}
#panel .seg button{flex:1;justify-content:center}
.tab{display:flex;flex-direction:column;gap:8px}
textarea{width:100%;height:180px;resize:vertical;background:var(--bg);padding:10px 12px}
.hint{color:var(--sub);font-size:12.5px;margin:0;text-align:center}
#drop{display:grid;justify-items:center;gap:6px;border:1.5px dashed var(--line);border-radius:12px;padding:22px 12px;text-align:center;color:var(--sub);cursor:pointer}
#drop .i{width:26px;height:26px}#drop:hover,#drop.over{border-color:var(--acc);color:var(--txt)}
#progress{color:var(--sub);font-size:12.5px}#progress:empty{display:none}
#files a{display:flex;justify-content:space-between;gap:10px;padding:8px 10px;border-radius:8px;color:inherit;text-decoration:none;word-break:break-all}
#files a:hover{background:var(--hover)}#files a span{color:var(--sub);white-space:nowrap;word-break:normal}

@media(max-width:1150px){.tools .label{display:none}.brand b{display:none}}
@media(max-width:720px){
  header{display:flex;flex-wrap:wrap;height:auto;padding:8px;justify-content:space-between}
  html,body{overflow:auto}#app{height:auto;min-height:100%}
  main{flex-direction:column}#stage{height:70vh;flex:none}#panel{width:auto;border-left:0}
}
</style></head><body>
<svg hidden xmlns="http://www.w3.org/2000/svg"><symbol id="i-logo" viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="10" rx="2"/><rect x="6" y="15" width="12" height="6" rx="1.5"/></symbol><symbol id="i-mouse" viewBox="0 0 24 24"><rect x="6" y="3" width="12" height="18" rx="6"/><path d="M12 7v4"/></symbol><symbol id="i-sound" viewBox="0 0 24 24"><path d="M4 9v6h4l5 4V5L8 9zM16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12"/></symbol><symbol id="i-mute" viewBox="0 0 24 24"><path d="M4 9v6h4l5 4V5L8 9zM17 9.5l5 5M22 9.5l-5 5"/></symbol><symbol id="i-keys" viewBox="0 0 24 24"><rect x="2" y="6" width="20" height="12" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 14h10"/></symbol><symbol id="i-panel" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M15 4v16"/></symbol><symbol id="i-full" viewBox="0 0 24 24"><path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/></symbol><symbol id="i-gear" viewBox="0 0 24 24"><path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2.2"/><circle cx="8" cy="17" r="2.2"/></symbol><symbol id="i-shot" viewBox="0 0 24 24"><rect x="3" y="7" width="18" height="13" rx="3"/><circle cx="12" cy="13.5" r="3.5"/><path d="M8 7l2-3h4l2 3"/></symbol><symbol id="i-up" viewBox="0 0 24 24"><path d="M12 16V5M7 9l5-5 5 5M5 20h14"/></symbol></svg>
<form id="login"><div class="card">
  <svg class="i"><use href="#i-logo"/></svg>
  <h1>Clavithor KVM</h1>
  <p>Tape le code affiché sur l'écran du bas de la Thor</p>
  <input id="code" inputmode="numeric" maxlength="6" autocomplete="one-time-code" aria-label="Code" autofocus>
  <button class="primary">Se connecter</button><div id="loginError" role="alert"></div>
</div></form>
<div id="app" hidden>
  <header>
    <div class="brand"><svg class="i"><use href="#i-logo"/></svg><b>Clavithor</b><span id="status">Connexion…</span></div>
    <div class="seg" id="view" role="group" aria-label="Écrans affichés">
      <button data-view="top">Haut</button><button data-view="both">Les deux</button><button data-view="bottom">Bas</button>
    </div>
    <nav class="tools">
      <button id="capture" title="Capturer la souris (maintenir Échap pour la libérer)"><svg class="i"><use href="#i-mouse"/></svg><span class="label">Souris</span></button>
      <button id="sound" title="Activer le son"><svg class="i"><use href="#i-mute"/></svg><span class="label">Son</span></button>
      <div class="pop">
        <button data-menu="keys" title="Raccourcis de la console"><svg class="i"><use href="#i-keys"/></svg><span class="label">Touches</span></button>
        <div class="menu" id="keys" hidden>
          <button data-combo="1">Menu Steam<kbd>Ctrl+1</kbd></button>
          <button data-combo="2">Menu rapide<kbd>Ctrl+2</kbd></button>
          <button data-combo="tab">Changer de fenêtre<kbd>Alt+Tab</kbd></button>
          <button data-combo="meta">Touche Windows<kbd>Win</kbd></button>
        </div>
      </div>
      <div class="pop">
        <button data-menu="shots" id="shotButton" title="Enregistrer l'image de la console sur ce PC"><svg class="i"><use href="#i-shot"/></svg><span class="label" id="shotLabel">Capture</span></button>
        <div class="menu" id="shots" hidden>
          <button id="snap">Photo de l'écran<kbd>PNG</kbd></button>
          <button id="record">Filmer<kbd>vidéo</kbd></button>
        </div>
      </div>
      <button id="toggle" title="Texte et fichiers"><svg class="i"><use href="#i-panel"/></svg><span class="label">Partage</span></button>
      <button id="full" title="Plein écran"><svg class="i"><use href="#i-full"/></svg><span class="label">Plein écran</span></button>
      <div class="pop">
        <button data-menu="settings" title="Réglages" aria-label="Réglages"><svg class="i"><use href="#i-gear"/></svg></button>
        <div class="menu" id="settings" hidden>
          <div class="seg" id="layout" role="group" aria-label="Disposition"><button data-side="0">Empilés</button><button data-side="1">Côte à côte</button></div>
          <label class="row" title="Pour viser dans un jeu : le curseur n'est alors pas dessiné ici">Souris de jeu<input type="checkbox" id="relative"></label>
          <label class="row" id="dragRow" title="Interface Steam : tirer avec le bouton gauche fait défiler, comme sur l'écran tactile">Glisser comme au doigt<input type="checkbox" id="drag" checked></label>
          <label class="row">Vidéo<select id="codec"><option value="h264">Matérielle</option><option value="vp8">Compatible</option></select></label>
          <label class="row">Infos de performance<input type="checkbox" id="perf"></label>
          <hr>
          <button id="again">Reconnecter</button>
          <button id="quit" class="danger" title="Ferme le contrôle à distance sur la Thor">Arrêter l'IPKVM</button>
        </div>
      </div>
    </nav>
  </header>
  <main>
    <div id="stage">
      <div id="screens">
        <video id="top" autoplay playsinline muted></video>
        <div id="split" title="Glisse pour changer la taille des écrans (double clic : par défaut)"></div>
        <video id="bottom" autoplay playsinline muted></video>
        <audio id="audio" autoplay></audio>
        <div id="cursor" hidden></div>
      </div>
      <div id="stats" hidden></div>
    </div>
    <aside id="panel">
      <div class="seg" id="tabs" role="tablist"><button data-tab="textTab">Texte</button><button data-tab="fileTab">Fichiers</button></div>
      <section class="tab" id="textTab">
        <textarea id="text" placeholder="Colle ou écris ton texte ici" aria-label="Texte à envoyer"></textarea>
        <button id="type" class="primary">Taper sur la Thor</button>
        <button id="copy">Copier sur la Thor</button>
        <button id="fetch">Récupérer depuis la Thor</button>
      </section>
      <section class="tab" id="fileTab" hidden>
        <div id="drop"><svg class="i"><use href="#i-up"/></svg><div>Glisse des fichiers ici<br>ou clique pour choisir</div></div>
        <input id="pick" type="file" multiple hidden>
        <div id="progress"></div>
        <div id="files"></div>
        <p class="hint">Dossier Téléchargements/Clavithor de la Thor</p>
      </section>
    </aside>
  </main>
  <div id="toast" role="status" hidden></div>
</div>
<script>
"use strict";
const $ = id => document.getElementById(id);
const api = (path, body) => fetch(path, body === undefined ? {} :
  {method: "POST", headers: {"X-KVM": "1", "Content-Type": "application/json"}, body: JSON.stringify(body)})
  .then(async r => { const j = await r.json(); if (!r.ok) throw new Error(j.error || r.status); return j; });
/* état de la liaison (pastille du haut) et messages passagers */
const status = (t, state = "wait") => { $("status").textContent = t; $("status").dataset.state = state; };
let toastTimer = 0;
const toast = t => {
  $("toast").textContent = t; $("toast").hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { $("toast").hidden = true; }, 3500);
};

/* Touches : position physique du navigateur -> code Linux (la disposition française reste celle de la Thor). */
const KEYS = {Escape:1,Digit1:2,Digit2:3,Digit3:4,Digit4:5,Digit5:6,Digit6:7,Digit7:8,Digit8:9,Digit9:10,Digit0:11,Minus:12,Equal:13,
Backspace:14,Tab:15,KeyQ:16,KeyW:17,KeyE:18,KeyR:19,KeyT:20,KeyY:21,KeyU:22,KeyI:23,KeyO:24,KeyP:25,BracketLeft:26,BracketRight:27,Enter:28,
ControlLeft:29,KeyA:30,KeyS:31,KeyD:32,KeyF:33,KeyG:34,KeyH:35,KeyJ:36,KeyK:37,KeyL:38,Semicolon:39,Quote:40,Backquote:41,ShiftLeft:42,
Backslash:43,KeyZ:44,KeyX:45,KeyC:46,KeyV:47,KeyB:48,KeyN:49,KeyM:50,Comma:51,Period:52,Slash:53,ShiftRight:54,NumpadMultiply:55,AltLeft:56,
Space:57,CapsLock:58,F1:59,F2:60,F3:61,F4:62,F5:63,F6:64,F7:65,F8:66,F9:67,F10:68,NumLock:69,ScrollLock:70,Numpad7:71,Numpad8:72,Numpad9:73,
NumpadSubtract:74,Numpad4:75,Numpad5:76,Numpad6:77,NumpadAdd:78,Numpad1:79,Numpad2:80,Numpad3:81,Numpad0:82,NumpadDecimal:83,IntlBackslash:86,
F11:87,F12:88,NumpadEnter:96,ControlRight:97,NumpadDivide:98,PrintScreen:99,AltRight:100,Home:102,ArrowUp:103,PageUp:104,ArrowLeft:105,
ArrowRight:106,End:107,ArrowDown:108,PageDown:109,Insert:110,Delete:111,Pause:119,MetaLeft:125,MetaRight:126,ContextMenu:127};

let pc = null, channel = null, desktop = false, direct = false, canFinger = false, held = new Set(), retry = null;
const send = m => { if (channel && channel.readyState === "open") channel.send(JSON.stringify(m)); };

async function connect() {
  clearTimeout(retry);
  stopRecording();  /* avant de couper : le film déjà pris est gardé */
  if (pc) pc.close();
  status("Connexion…");
  const peer = pc = new RTCPeerConnection();
  const offer = await api("/api/offer", {codec: $("codec").value, view});
  if (peer !== pc) return;
  desktop = offer.desktop;
  direct = offer.direct;
  canFinger = !!offer.finger;
  $("dragRow").hidden = !canFinger;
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
    channel.onopen = () => status(desktop ? "Connecté · mode bureau" : "Connecté · mode jeu", "ok");
  };
  peer.onconnectionstatechange = () => {
    if (peer !== pc) return;
    if (["failed", "disconnected", "closed"].includes(peer.connectionState)) {
      status("Reconnexion…"); retry = setTimeout(() => connect().catch(fail), 2500);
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
    status("La Thor ne répond pas…", "off"); clearTimeout(retry); retry = setTimeout(() => connect().catch(fail), 2500);
  } else { status("Déconnecté", "off"); toast(e.message); }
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
const typingHere = () => ["TEXTAREA", "INPUT", "SELECT"].includes(document.activeElement.tagName) && document.activeElement.type !== "checkbox";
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
const releaseAll = () => { held.clear(); fingering = false; send({t: "release"}); };
addEventListener("blur", releaseAll);
document.addEventListener("visibilitychange", () => document.hidden && releaseAll());
document.querySelectorAll("header button, #panel button").forEach(b => b.addEventListener("mouseup", () => b.blur()));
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
  if (locked()) toast("Souris capturée · maintiens Échap pour la libérer");
  if (!locked()) releaseAll();
  drawCursor();
});
let wheelX = 0, wheelY = 0, fingering = false;
/* Steam ne fait défiler qu'au doigt : en mode jeu, le bouton gauche pose un doigt */
const asFinger = () => canFinger && !desktop && !relative() && $("drag").checked;
const finger = p => send({t: "f", p, ...spot});
const liftFinger = () => { if (fingering) { fingering = false; finger("up"); } };
top_.addEventListener("lostpointercapture", liftFinger);
top_.addEventListener("pointermove", e => {
  if (relative()) return send({t: "m", dx: Math.round(e.movementX), dy: Math.round(e.movementY)});
  if (locked()) {
    const b = box(top_);
    spot.x = clamp(spot.x + e.movementX / b.w); spot.y = clamp(spot.y + e.movementY / b.h);
  } else Object.assign(spot, inside(top_, e));
  if (fingering) finger("move"); else send({t: "a", ...spot});
  drawCursor();
});
for (const [type, d] of [["pointerdown", 1], ["pointerup", 0]]) top_.addEventListener(type, e => {
  e.preventDefault();
  document.activeElement.blur();
  if (d && !locked()) { top_.setPointerCapture(e.pointerId); Object.assign(spot, inside(top_, e)); }
  const abs = !relative();
  if (e.button === 0 && (d ? asFinger() : fingering)) {
    if (d) { fingering = true; finger("down"); } else liftFinger();
    return;
  }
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
  $("sound").classList.toggle("on", on); $("sound").title = on ? "Couper le son" : "Activer le son";
  $("sound").querySelector("use").setAttribute("href", on ? "#i-sound" : "#i-mute");
};
$("audio").muted = true;
/* Capture : tout se passe dans ce navigateur, rien n'est gardé sur la Thor */
const stamp = () => new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 19).replace("T", " ").replace(/:/g, "-");
function download(blob, name) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = name; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
  toast("Enregistré dans tes téléchargements : " + name);
}
const visibleScreens = () => ["top", "bottom"].map($).filter(v => !v.hidden && v.videoWidth);
/* les écrans affichés, assemblés comme sur la page : l'un sur l'autre ou côte à côte */
function paintScreens(canvas, videos) {
  const beside = $("screens").classList.contains("side");
  const w = videos.map(v => v.videoWidth), h = videos.map(v => v.videoHeight);
  const sum = a => a.reduce((x, y) => x + y, 0);
  if (!canvas.width) { canvas.width = beside ? sum(w) : Math.max(...w); canvas.height = beside ? Math.max(...h) : sum(h); }
  const g = canvas.getContext("2d");
  g.fillStyle = "#000"; g.fillRect(0, 0, canvas.width, canvas.height);
  let at = 0;
  videos.forEach((v, i) => {
    g.drawImage(v, beside ? at : (canvas.width - w[i]) / 2, beside ? (canvas.height - h[i]) / 2 : at, w[i], h[i]);
    at += beside ? w[i] : h[i];
  });
}
$("snap").onclick = () => {
  closeMenus();
  const videos = visibleScreens();
  if (!videos.length) return toast("Pas encore d'image");
  const canvas = document.createElement("canvas");
  canvas.width = 0;
  paintScreens(canvas, videos);
  canvas.toBlob(b => download(b, `Thor ${stamp()}.png`), "image/png");
};
let recording = null;
const stopRecording = () => { if (recording) recording.stop(); };
function startRecording() {
  const videos = visibleScreens();
  if (!videos.length) return toast("Pas encore d'image");
  let stream, painter = 0;
  if (videos.length === 1) stream = new MediaStream(videos[0].srcObject.getVideoTracks());
  else {
    const canvas = document.createElement("canvas");
    canvas.width = 0;
    paintScreens(canvas, videos);
    painter = setInterval(() => paintScreens(canvas, videos), 33);
    stream = canvas.captureStream(30);
  }
  const sound = $("audio").srcObject;
  if (sound) sound.getAudioTracks().forEach(t => stream.addTrack(t));
  const type = ["video/mp4;codecs=avc1,opus", "video/webm;codecs=vp9,opus", "video/webm"].find(t => MediaRecorder.isTypeSupported(t));
  const recorder = new MediaRecorder(stream, {mimeType: type, videoBitsPerSecond: 12e6});
  const parts = [], name = `Thor ${stamp()}.${type.startsWith("video/mp4") ? "mp4" : "webm"}`, began = Date.now();
  const clock = () => {
    const s = Math.floor((Date.now() - began) / 1000);
    $("shotLabel").textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
  };
  const timer = setInterval(clock, 1000);
  recorder.ondataavailable = e => e.data.size && parts.push(e.data);
  recorder.onstop = () => {
    clearInterval(timer); clearInterval(painter); recording = null;
    $("shotButton").classList.remove("on"); $("shotLabel").textContent = "Capture";
    $("record").firstChild.textContent = "Filmer";
    if (parts.length) download(new Blob(parts, {type}), name);
  };
  recorder.start(1000);
  recording = recorder;
  $("shotButton").classList.add("on"); $("record").firstChild.textContent = "Arrêter le film";
  clock();
  toast(painter ? "Film en cours · garde cet onglet à l'écran" : "Film en cours");
}
$("record").onclick = () => { closeMenus(); recording ? stopRecording() : startRecording(); };
/* Disposition, retenue par ce navigateur */
const memory = {get: k => { try { return localStorage.getItem("kvm." + k); } catch { return null; } },
                set: (k, v) => { try { localStorage.setItem("kvm." + k, v); } catch {} }};
let shown = ["top", "bottom"], view = memory.get("view") || "both";
const mark = (group, key, value) => $(group).querySelectorAll("button").forEach(b => {
  b.classList.toggle("on", b.dataset[key] === value); b.setAttribute("aria-pressed", b.dataset[key] === value);
});
function applyView(videos) {
  shown = videos || shown;
  mark("view", "view", view);
  for (const name of ["top", "bottom"]) $(name).hidden = !shown.includes(name) || (view !== "both" && view !== name);
  $("split").hidden = $("top").hidden || $("bottom").hidden;
  $("screens").classList.toggle("single", $("split").hidden);
  drawCursor();
}
function setShare(a) {
  a = Math.min(0.9, Math.max(0.1, a));
  $("screens").style.setProperty("--a", a); $("screens").style.setProperty("--b", 1 - a);
  memory.set("share", a); drawCursor();
}
function setSide(on) {
  $("screens").classList.toggle("side", on); mark("layout", "side", on ? "1" : "0");
  memory.set("side", on ? "1" : "0"); drawCursor();
}
$("view").querySelectorAll("button").forEach(b => b.onclick = () => {
  if (view === b.dataset.view) return;
  view = b.dataset.view; memory.set("view", view); applyView(); connect().catch(fail);
});
$("layout").querySelectorAll("button").forEach(b => b.onclick = () => setSide(b.dataset.side === "1"));
applyView();
setSide(memory.get("side") === "1");
if (memory.get("share")) setShare(+memory.get("share"));

/* Menus, panneau de partage et infos */
const closeMenus = keep => document.querySelectorAll(".menu").forEach(m => { if (m !== keep) m.hidden = true; });
document.querySelectorAll("[data-menu]").forEach(b => b.onclick = () => {
  const menu = $(b.dataset.menu); closeMenus(menu); menu.hidden = !menu.hidden;
});
addEventListener("pointerdown", e => { if (!e.target.closest(".pop")) closeMenus(); }, true);
$("keys").addEventListener("click", () => closeMenus());
function showPanel(on) {
  $("panel").hidden = !on; $("toggle").classList.toggle("on", on); memory.set("panel", on ? "1" : "0"); drawCursor();
}
function showTab(id) {
  mark("tabs", "tab", id);
  for (const t of ["textTab", "fileTab"]) $(t).hidden = t !== id;
}
$("toggle").onclick = () => showPanel($("panel").hidden);
$("tabs").querySelectorAll("button").forEach(b => b.onclick = () => showTab(b.dataset.tab));
showPanel(memory.get("panel") !== "0");
showTab("textTab");
const showStats = on => { $("stats").hidden = !on; $("perf").checked = on; memory.set("perf", on ? "1" : "0"); };
$("perf").onchange = () => { showStats($("perf").checked); $("perf").blur(); };
$("drag").checked = memory.get("drag") !== "0";
$("drag").onchange = () => { memory.set("drag", $("drag").checked ? "1" : "0"); $("drag").blur(); };
$("relative").onchange = () => { $("relative").blur(); drawCursor(); };
showStats(memory.get("perf") === "1");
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
  clearTimeout(retry); stopRecording(); if (pc) { pc.close(); pc = null; }
  closeMenus(); status("IPKVM arrêté", "off");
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
    stopRecording(); bye(); pc.close(); pc = null; paused = true; clearTimeout(retry); status("En pause");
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
$("again").onclick = () => { closeMenus(); connect().catch(fail); };
$("codec").onchange = () => { $("codec").blur(); connect().catch(fail); };

/* Texte */
$("type").onclick = () => { toast("Saisie en cours…"); api("/api/text", {text: $("text").value, type: true})
  .then(r => toast(r.missed ? r.missed + " caractère(s) impossibles à taper" : "Texte tapé"), fail); };
$("copy").onclick = () => api("/api/text", {text: $("text").value}).then(r => toast(r.ok ?
  "Copié sur la Thor" : "Presse-papiers indisponible en mode jeu : utilise « Taper »"), fail);
$("fetch").onclick = () => api("/api/clipboard").then(async r => {
  if (!r.ok) return toast("Presse-papiers de la Thor illisible");
  $("text").value = r.text;
  try { await navigator.clipboard.writeText(r.text); toast("Copié aussi sur ce PC"); }
  catch { toast("Texte récupéré"); }
}, fail);

/* Fichiers */
async function refreshFiles() {
  const list = await api("/api/files");
  $("files").replaceChildren(...list.map(f => {
    const a = document.createElement("a");
    a.href = "/files/" + encodeURIComponent(f.name);
    const size = document.createElement("span");
    size.textContent = f.size < 1e6 ? Math.ceil(f.size / 1e3) + " Ko" : (f.size / 1e6).toFixed(1) + " Mo";
    a.append(f.name, size);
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
  showPanel(true); showTab("fileTab");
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
