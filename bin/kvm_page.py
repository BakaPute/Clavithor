"""La page web de l'IPKVM (en .py pour être livrée avec le reste du programme)."""

PAGE = r"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><title>OmniThor KVM</title>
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
#screens video{width:100%;min-width:0;min-height:0;object-fit:contain;touch-action:none;cursor:default}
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

#play{width:320px}#play .row span:last-child{color:var(--sub)}
#play input[type=range]{flex:1;min-width:0;padding:0;accent-color:var(--acc)}#play .primary{justify-content:center;background:var(--acc);padding:10px}
#play .primary:hover{background:#63d8ee}#play p{margin:0;padding:4px 12px;color:var(--sub);font-size:12.5px}
#speedResult b{display:block;color:var(--txt);font-size:14px;margin-bottom:2px}
#app.playing [data-view=bottom]{display:none}
#app.aim #top{cursor:none}
#app.playing:fullscreen header,#app.playing:fullscreen #panel,#app.playing:fullscreen #stats{display:none}
#app.playing:fullscreen #screens.single{padding:0;background:#000}
#hud{position:absolute;left:10px;top:10px;padding:5px 11px;border-radius:8px;background:#000b;color:#dfe6f3;font:12px ui-monospace,Consolas,monospace;pointer-events:none;z-index:5}

#panel{width:300px;flex:none;display:flex;flex-direction:column;gap:10px;padding:12px;background:var(--bar);border-left:1px solid var(--line);overflow:auto}
#panel .seg button{flex:1;justify-content:center}
.tab{display:flex;flex-direction:column;gap:8px}
textarea{width:100%;height:180px;resize:vertical;background:var(--bg);padding:10px 12px}
.hint{color:var(--sub);font-size:12.5px;margin:0;text-align:center}
#drop{display:grid;justify-items:center;gap:6px;border:1.5px dashed var(--line);border-radius:12px;padding:22px 12px;text-align:center;color:var(--sub);cursor:pointer}
#drop .i{width:26px;height:26px}#drop:hover,#drop.over{border-color:var(--acc);color:var(--txt)}
#progress{color:var(--sub);font-size:12.5px}#progress:empty{display:none}
.bar{display:flex;gap:8px}.bar select{flex:1;min-width:0}
#where{color:var(--sub);font-size:12.5px;word-break:break-word}#where:empty{display:none}
#files .row{flex:1;min-width:0;width:100%;display:flex;align-items:center;gap:10px;padding:8px 10px;border:0;border-radius:8px;background:none;color:inherit;text-align:left;text-decoration:none}
#files .row:hover,#files .get:hover{background:var(--hover)}
#files .i{width:18px;height:18px;flex:none;color:var(--sub)}
#files b{flex:1;min-width:0;font-weight:400;overflow-wrap:anywhere}#files span{color:var(--sub);white-space:nowrap}
#saveList{display:flex;flex-direction:column;gap:8px}
#saveList .copy{border:1px solid var(--line);border-radius:10px;padding:10px;display:flex;flex-direction:column;gap:8px}
#saveList .copy b{font-weight:600}#saveList .copy span{color:var(--sub);font-size:12.5px}
#saveList .do{display:flex;gap:6px}#saveList .do button{flex:1;padding:6px;font-size:12.5px;min-height:32px}
#files .pair{display:flex}#files .get{display:grid;place-items:center;padding:0 10px;border-radius:8px}

@media(max-width:1150px){.tools .label{display:none}.brand b{display:none}}
@media(max-width:720px){
  header{display:flex;flex-wrap:wrap;height:auto;padding:8px;justify-content:space-between}
  html,body{overflow:auto}#app{height:auto;min-height:100%}
  main{flex-direction:column}#stage{height:70vh;flex:none}#panel{width:auto;border-left:0}
}
</style></head><body>
<svg hidden xmlns="http://www.w3.org/2000/svg"><symbol id="i-logo" viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="10" rx="2"/><rect x="6" y="15" width="12" height="6" rx="1.5"/></symbol><symbol id="i-mouse" viewBox="0 0 24 24"><rect x="6" y="3" width="12" height="18" rx="6"/><path d="M12 7v4"/></symbol><symbol id="i-sound" viewBox="0 0 24 24"><path d="M4 9v6h4l5 4V5L8 9zM16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12"/></symbol><symbol id="i-mute" viewBox="0 0 24 24"><path d="M4 9v6h4l5 4V5L8 9zM17 9.5l5 5M22 9.5l-5 5"/></symbol><symbol id="i-keys" viewBox="0 0 24 24"><rect x="2" y="6" width="20" height="12" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 14h10"/></symbol><symbol id="i-panel" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M15 4v16"/></symbol><symbol id="i-full" viewBox="0 0 24 24"><path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/></symbol><symbol id="i-gear" viewBox="0 0 24 24"><path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2.2"/><circle cx="8" cy="17" r="2.2"/></symbol><symbol id="i-shot" viewBox="0 0 24 24"><rect x="3" y="7" width="18" height="13" rx="3"/><circle cx="12" cy="13.5" r="3.5"/><path d="M8 7l2-3h4l2 3"/></symbol><symbol id="i-pad" viewBox="0 0 24 24"><path d="M7 7h10a5 5 0 0 1 4.9 6l-.8 3.6a2.6 2.6 0 0 1-4.6.9L14.6 15H9.4l-1.9 2.5a2.6 2.6 0 0 1-4.6-.9L2.1 13A5 5 0 0 1 7 7zM7 10v3M5.5 11.5h3M15.5 10.5h.01M17.5 12.5h.01"/></symbol><symbol id="i-up" viewBox="0 0 24 24"><path d="M12 16V5M7 9l5-5 5 5M5 20h14"/></symbol><symbol id="i-down" viewBox="0 0 24 24"><path d="M12 4v11M7 11l5 5 5-5M5 20h14"/></symbol><symbol id="i-file" viewBox="0 0 24 24"><path d="M6 3h8l4 4v14H6zM14 3v4h4"/></symbol><symbol id="i-folder" viewBox="0 0 24 24"><path d="M3 6h6l2 2h10v11H3z"/></symbol><symbol id="i-back" viewBox="0 0 24 24"><path d="M10 6l-6 6 6 6M4 12h16"/></symbol></svg>
<form id="login"><div class="card">
  <svg class="i"><use href="#i-logo"/></svg>
  <h1>OmniThor KVM</h1>
  <p>Tape le code affiché sur l'écran du bas de la Thor</p>
  <input id="code" inputmode="numeric" maxlength="6" autocomplete="one-time-code" aria-label="Code" autofocus>
  <button class="primary">Se connecter</button><div id="loginError" role="alert"></div>
</div></form>
<div id="app" hidden>
  <header>
    <div class="brand"><svg class="i"><use href="#i-logo"/></svg><b>OmniThor</b><span id="status">Connexion…</span></div>
    <div class="seg" id="view" role="group" aria-label="Écrans affichés">
      <button data-view="top">Haut</button><button data-view="both">Les deux</button><button data-view="bottom">Bas</button>
    </div>
    <nav class="tools">
      <div class="pop" id="playPop">
        <button data-menu="play" title="Jouer au clavier et à la souris, avec le moins de retard possible"><svg class="i"><use href="#i-pad"/></svg><span class="label">Jouer</span></button>
        <div class="menu" id="play" hidden>
          <label class="row">Définition<select id="gHeight"><option value="720">720p</option><option value="900">900p</option><option value="1080">1080p</option></select></label>
          <label class="row">Images par seconde<select id="gFps"><option>30</option><option>60</option><option>90</option><option>120</option></select></label>
          <label class="row">Débit<input type="range" id="gRate" min="2" max="60" step="1"><span id="gRateText"></span></label>
          <label class="row" title="Baisse le débit quand le réseau sature, puis le remonte">Débit automatique<input type="checkbox" id="gAuto"></label>
          <label class="row" title="La puce graphique de la Thor prépare l'image. À couper si les couleurs sont fausses">Capture rapide<input type="checkbox" id="gFast"></label>
          <label class="row" title="Automatique : le curseur se voit, et la visée s'active quand le jeu cache le sien">Souris<select id="gMouse"><option value="auto">Automatique</option><option value="cursor">Curseur visible</option><option value="aim">Visée</option></select></label>
          <label class="row">Plein écran au lancement<input type="checkbox" id="gFull"></label>
          <label class="row">Afficher le retard<input type="checkbox" id="gHud"></label>
          <button id="speed">Tester le débit<kbd>4 s</kbd></button>
          <p id="speedResult" hidden><b></b><span></span></p>
          <button id="launch" class="primary">Lancer le mode jeu</button>
          <p>Échap va au jeu ; deux fois de suite, il libère la souris.</p>
          <p>Quitter : Ctrl+Alt+Maj+Q. Curseur ou visée : Ctrl+Alt+Maj+M.</p>
        </div>
      </div>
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
      <div id="hud" hidden></div>
    </div>
    <aside id="panel">
      <div class="seg" id="tabs" role="tablist"><button data-tab="textTab">Texte</button><button data-tab="fileTab">Fichiers</button><button data-tab="saveTab">Parties</button></div>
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
        <p class="hint" id="dropWhere" hidden>Les envois iront dans Téléchargements/OmniThor</p>
        <div class="bar"><select id="place" aria-label="Dossier de la Thor"></select><button id="reload" title="Actualiser">↻</button></div>
        <div id="where" translate="no"></div>
        <div id="files"></div>
        <p class="hint">Clique sur un fichier pour le télécharger sur ce PC</p>
      </section>
      <section class="tab" id="saveTab" hidden>
        <p class="hint">Copie les sauvegardes d'un jeu, garde-les sur ce PC, ou reviens en arrière</p>
        <div class="bar"><select id="saveGame" aria-label="Jeu"></select><button id="saveReload" title="Actualiser">↻</button></div>
        <button id="saveMake" class="primary">Copier les sauvegardes maintenant</button>
        <div id="saveList"></div>
        <button id="saveSend">Envoyer une copie depuis ce PC</button>
        <input id="savePick" type="file" accept=".zip" hidden>
        <div id="saveNote" class="hint"></div>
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
  .then(async r => { const j = await r.json(); if (!r.ok) throw Object.assign(new Error(j.error || r.status), {code: r.status}); return j; });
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
/* tant que quelque chose est enfoncé sur la Thor, lui dire chaque seconde qu'on est là : réseau coupé, elle relâche tout */
const pressed = new Set();
const send = m => {
  if (m.t === "release") pressed.clear();
  else if (m.t === "k" || m.t === "b") pressed[m.d ? "add" : "delete"](m.t + (m.t === "k" ? m.c : m.b));
  else if (m.t === "f" || m.t === "touch") pressed[m.p === "up" ? "delete" : "add"](m.t);
  if (channel && channel.readyState === "open") channel.send(JSON.stringify(m));
};
setInterval(() => pressed.size && send({t: "here"}), 1000);
/* mode jeu : la souris a son propre canal, où un message perdu ne retarde pas les suivants */
let playing = false, gameView = "top", hides = null, fast = null, tuned = null;
let freed = false;  /* souris rendue au PC par un double Échap, jusqu'au prochain clic dans l'image */
const aiming = () => playing && !freed && ($("gMouse").value === "aim" || ($("gMouse").value === "auto" && hides === true));
const sendMouse = m => { if (fast && fast.readyState === "open") fast.send(JSON.stringify(m)); else send(m); };
const pings = new Map();
let pingId = 0;
const ping = () => new Promise(done => {
  const id = ++pingId, end = setTimeout(() => { pings.delete(id); done(null); }, 1000);
  pings.set(id, {at: performance.now(), done: ms => { clearTimeout(end); done(ms); }});
  sendMouse({t: "ping", i: id});
});
function onChannelText(e) {
  let m; try { m = JSON.parse(e.data); } catch { return; }
  if (m.t === "cursor") { hides = m.hidden; return followAim(); }
  if (m.t === "shown") { tuned = m.game || null; return; }
  if (m.t === "taken") { given = true; clearTimeout(retry); if (pc) { pc.close(); pc = null; } return showGiven(); }
  if (m.t === "still") return toast("L'écran de la Thor est immobile : clique dessus pour réveiller l'image");
  if (m.t === "trouble") { status("Pas d'image de la Thor", "off"); return toast(m.text); }
  const p = m.t === "ping" && pings.get(m.i);
  if (p) { pings.delete(m.i); p.done(performance.now() - p.at); }
}

/* chaque onglet a son nom : la Thor n'en sert qu'un à la fois, et deux onglets ne doivent pas se couper sans fin */
const page = Math.random().toString(36).slice(2) + Date.now().toString(36);
let given = false;
const showGiven = () => { status("Ouvert ailleurs", "off"); toast("OmniThor est ouvert dans une autre fenêtre : clique sur Reconnecter pour revenir ici"); };
const asking = () => ({view: playing ? gameView : view, game: playing ? gameSettings() : null, fast: $("gFast").checked});
/* changer d'écran ou de mode sans refaire la connexion */
function show() {
  if (!channel || channel.readyState !== "open" || !pc || pc.connectionState !== "connected") return connect().catch(fail);
  stopRecording(); stuck = 0; shownBefore = -1;
  send({t: "show", ...asking()});
}
async function connect(auto) {
  clearTimeout(retry);
  stopRecording();  /* avant de couper : le film déjà pris est gardé */
  if (pc) pc.close();
  given = false;
  status("Connexion…");
  const peer = pc = new RTCPeerConnection();
  const offer = await api("/api/offer", {codec: $("codec").value, page, auto: auto === true, ...asking()});
  if (peer !== pc) return;
  tuned = offer.game || null;
  fast = null;
  desktop = offer.desktop;
  direct = offer.direct;
  canFinger = !!offer.finger;
  $("dragRow").hidden = !canFinger;
  $("playPop").hidden = desktop;  /* le mode jeu lit gamescope, absent du bureau */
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
    e.channel.onmessage = onChannelText;
    if (e.channel.label === "mouse") { fast = e.channel; return; }
    channel = e.channel;
    channel.onopen = () => { status(desktop ? "Connecté · mode bureau" : "Connecté · mode jeu", "ok"); tellSound(); };
  };
  peer.onconnectionstatechange = () => {
    if (peer !== pc) return;
    if (["failed", "disconnected", "closed"].includes(peer.connectionState)) {
      if (given) return;
      status("Reconnexion…"); retry = setTimeout(() => connect(true).catch(fail), 1500);
    }
  };
  await peer.setRemoteDescription({type: "offer", sdp: offer.sdp});
  await peer.setLocalDescription(await peer.createAnswer());
  await new Promise(done => {
    if (peer.iceGatheringState === "complete") return done();
    peer.onicegatheringstatechange = () => peer.iceGatheringState === "complete" && done();
    setTimeout(done, 500);  /* la Thor découvre de toute façon l'adresse du navigateur au premier échange */
  });
  await api("/api/answer", {sdp: peer.localDescription.sdp});
  /* la liaison ne se fait pas (15 s) : recommencer, plutôt que d'attendre sans fin */
  setTimeout(() => {
    if (peer === pc && peer.connectionState !== "connected") { status("Reconnexion…"); connect(true).catch(fail); }
  }, 15000);
  /* les images arrivent mais ce navigateur ne sait pas les lire : passer à la vidéo compatible */
  if ($("codec").value === "h264") setTimeout(async () => {
    if (peer !== pc || peer.connectionState !== "connected") return;
    let bytes = 0, frames = 0;
    (await peer.getStats()).forEach(r => { if (r.type === "inbound-rtp" && r.kind === "video") { bytes += r.bytesReceived; frames += r.framesDecoded || 0; } });
    if (peer === pc && bytes > 50000 && !frames) { $("codec").value = "vp8"; connect().catch(fail); }
  }, 8000);
}
const fail = e => {
  if (/Code demandé/.test(e.message)) return showLogin();
  if (e.code === 409) { given = true; return showGiven(); }
  if (e instanceof TypeError) {  /* la Thor ne répond pas : changement de mode, on patiente */
    status("La Thor ne répond pas…", "off"); clearTimeout(retry); retry = setTimeout(() => connect(true).catch(fail), 2000);
  } else {  /* la Thor explique pourquoi : on le dit, et on réessaie sans bruit */
    status("Déconnecté", "off"); toast(e.message);
    clearTimeout(retry); retry = setTimeout(() => connect(true).catch(fail), 8000);
  }
};

function showLogin() { $("app").hidden = true; $("login").hidden = false; }
function start() { $("login").hidden = true; $("app").hidden = false; refreshFiles(); connect().catch(fail); }
$("login").onsubmit = e => {
  e.preventDefault();
  api("/api/login", {code: $("code").value.trim()}).then(start, x => { $("loginError").textContent = x.message; });
};
api("/api/files").then(start, showLogin);

let stuck = 0, shownBefore = -1, healedAt = 0, healed = 0;
/* Mesures : images par seconde lues sur la Thor, envoyées, puis affichées ici */
setInterval(async () => {
  if ($("app").hidden || !pc || pc.connectionState !== "connected") return;
  try {
    const peer = pc, s = await api("/api/stats"), got = [];
    if (!s.live && peer === pc && !given) return connect(true).catch(fail);  /* la Thor a relancé sa vidéo */
    let shownNow = 0;
    const hiddenIds = ["top", "bottom"].filter(n => $(n).hidden && $(n).srcObject).map(n => $(n).srcObject.getVideoTracks()[0].id);
    (await peer.getStats()).forEach(r => r.type === "inbound-rtp" && r.kind === "video" && !hiddenIds.includes(r.trackIdentifier) && (shownNow += r.framesDecoded || 0,
      got.push((r.frameWidth > 1000 ? "haut " : "bas ") + (r.framesPerSecond || 0))));
    /* la Thor filme mais plus rien ne s'affiche : reconnecter, au plus toutes les 15 s */
    if (shownNow !== shownBefore && shownBefore > 0) healed = 0;
    stuck = shownNow === shownBefore && (!shownNow || (s.rates.capture_top || 0) + (s.rates.capture_bottom || 0) > 3) ? stuck + 1 : 0;
    shownBefore = shownNow;
    if (stuck >= 2 && peer === pc && Date.now() - healedAt > 12000) {
      stuck = 0; healedAt = Date.now(); toast("Image arrêtée : je la relance");
      if (healed++ % 2 === 0) send({t: "refresh"}); else return connect(true).catch(fail);  /* d'abord la capture seule */
    }
    const list = prefix => ["top", "bottom"].filter(n => prefix + n in s.rates)
      .map(n => (n === "top" ? "haut " : "bas ") + s.rates[prefix + n]).join(", ") || "0";
    lastSound = s.sound || {}; checkSound();
    $("stats").textContent = "Images/s · capture : " + list("capture_") + " · envoi : " + list("envoi_") +
      " · reçu : " + got.join(", ") + (s.pointer ? " · pointeur : " + s.pointer : (direct ? "" : " · pointeur relatif")) +
      " · son : " + (!lastSound.on ? "coupé" : lastSound.flowing ? (lastSound.level === null ? "silence" : lastSound.level + " dB") : "rien") +
      (lastSound.way ? " (" + lastSound.way + (lastSound.error ? ", " + lastSound.error : "") + ")" : "");
    if (playing && s.delay !== null) thorDelay = s.delay;
  } catch {}
}, 3000);

/* Clavier */
/* la lettre écrite sur la touche : sur un AZERTY, « Q » n'est pas à la même place que sur un QWERTY */
let letters = null;
if (navigator.keyboard && navigator.keyboard.getLayoutMap) navigator.keyboard.getLayoutMap().then(m => { letters = m; }, () => {});
const letterOf = e => {
  const c = (letters && letters.get(e.code)) || e.key;
  return c.length === 1 ? c.toLowerCase() : "";
};
const typingHere = () => ["TEXTAREA", "INPUT", "SELECT"].includes(document.activeElement.tagName) && document.activeElement.type !== "checkbox";
const onMac = /Mac/.test(navigator.platform || "");
function onKey(e, down) {
  const code = KEYS[e.code];
  /* une touche déjà tenue sur la Thor y est toujours relâchée, même si l'on écrit maintenant dans la page */
  if (!code || $("app").hidden || (typingHere() && (down || !held.has(code)))) return;
  e.preventDefault();
  const letter = playing && e.ctrlKey && e.altKey && e.shiftKey ? letterOf(e) : "";
  if (letter && "qms".includes(letter)) {
    if (!down || e.repeat) return;
    releaseAll();
    if (letter === "q") stopGame();
    if (letter === "m") {  /* l'autre souris ; « automatique » si c'est ce qu'il donnerait */
      const want = !aiming();
      $("gMouse").value = (hides === true) === want ? "auto" : want ? "aim" : "cursor"; saveGame(); followAim();
    }
    if (letter === "s") { $("gHud").checked = !$("gHud").checked; saveGame(); }
    return;
  }
  if (e.repeat && playing) return;
  if (code === 1 && playing && escapeKey(down)) return;
  if (down && aiming() && !locked()) grabMouse();
  if (down) { held.add(code); } else { held.delete(code); }
  send({t: "k", c: code, d: down ? 1 : 0});
  /* un Mac ne dit jamais la fin des touches frappées avec Commande */
  if (onMac && !down && e.key === "Meta") { held.forEach(c => send({t: "k", c, d: 0})); held.clear(); }
}
addEventListener("keydown", e => onKey(e, true));
addEventListener("keyup", e => onKey(e, false));
const releaseAll = () => { held.clear(); fingering = false; touching = null; send({t: "release"}); };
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
/* pour viser, la souris commande le jeu dès qu'elle est sur l'image, même quand le navigateur ne veut pas (encore) la capturer */
const relative = () => !direct || (playing ? aiming() : locked() && $("relative").checked);
const spot = {x: 0.5, y: 0.5};
const clamp = v => Math.min(1, Math.max(0, v));
function box(video) {  /* le rectangle réellement occupé par l'image */
  const r = video.getBoundingClientRect(), vw = video.videoWidth || 16, vh = video.videoHeight || 9;
  const s = Math.min(r.width / vw, r.height / vh);
  return {x: r.left + (r.width - vw * s) / 2, y: r.top + (r.height - vh * s) / 2, w: vw * s, h: vh * s};
}
function drawCursor() {
  $("app").classList.toggle("aim", aiming());
  const show = locked() && !relative(), c = $("cursor");
  c.hidden = !show;
  if (!show) return;
  const b = box(top_);
  c.style.left = b.x + spot.x * b.w + "px"; c.style.top = b.y + spot.y * b.h + "px";
}
$("capture").onclick = () => top_.requestPointerLock();
document.addEventListener("pointerlockchange", () => {
  $("capture").classList.toggle("on", locked());
  if (locked() && !playing) toast("Souris capturée · maintiens Échap pour la libérer");
  if (!locked()) {
    const asked = lettingGo; lettingGo = false;
    if (!asked && aiming() && document.hasFocus()) held.has(1) ? freeMouse() : browserEscape();
    else releaseAll();
  }
  drawCursor();
});
/* Mode jeu : un Échap va au jeu, deux de suite rendent la souris. En fenêtre, le navigateur garde Échap pour lui et
   lâche la souris sans rien dire d'autre : c'est à cela qu'on le reconnaît. */
let lettingGo = false, escapedAt = 0, escapeSwallowed = false;
const DOUBLE_MS = 400;
function unlock() { if (document.pointerLockElement) { lettingGo = true; document.exitPointerLock(); } }
function browserEscape() {
  escapedAt = performance.now();
  send({t: "k", c: 1, d: 1}); setTimeout(() => send({t: "k", c: 1, d: 0}), 50);
  setTimeout(() => { if (aiming() && !locked() && document.hasFocus()) grabMouse(); }, 1400);  /* refusé avant, par le navigateur */
}
function escapeKey(down) {  /* vrai : la touche ne va pas au jeu */
  if (!down) { const swallowed = escapeSwallowed; escapeSwallowed = false; return swallowed; }
  const now = performance.now();
  if (now - escapedAt < DOUBLE_MS) { escapedAt = 0; escapeSwallowed = true; freeMouse(); return true; }
  /* sans visée ni plein écran il n'y a rien à quitter : deux Échap restent deux Échap */
  escapedAt = aiming() || document.fullscreenElement ? now : 0;
  return false;
}
function freeMouse() {
  freed = true; releaseAll(); unlock();
  if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
  drawCursor(); toast("Souris libérée · clique dans l'image pour reprendre");
}
let wheelX = 0, wheelY = 0, fingering = false;
/* Steam ne fait défiler qu'au doigt : en mode jeu, le bouton gauche pose un doigt */
const asFinger = () => canFinger && !desktop && !relative() && $("drag").checked;
const finger = p => send({t: "f", p, ...spot});
const liftFinger = () => { if (fingering) { fingering = false; finger("up"); } };
top_.addEventListener("lostpointercapture", liftFinger);
/* Mode jeu : les mouvements bruts, sans attendre l'image suivante du navigateur, regroupés toutes les 2 ms */
const raw = "onpointerrawupdate" in window;
let moveX = 0, moveY = 0, movedAt = 0, moveTimer = 0;
function flushMove() {
  clearTimeout(moveTimer); moveTimer = 0;
  const dx = Math.trunc(moveX), dy = Math.trunc(moveY);
  if (!dx && !dy) return;
  moveX -= dx; moveY -= dy; movedAt = performance.now();
  sendMouse({t: "m", dx, dy});
}
function rawMove(e) {
  if (!playing || freed || !relative()) return;
  moveX += e.movementX; moveY += e.movementY;
  const wait = 2 - (performance.now() - movedAt);
  if (wait <= 0) flushMove(); else if (!moveTimer) moveTimer = setTimeout(flushMove, wait);
}
if (raw) top_.addEventListener("pointerrawupdate", rawMove);
for (const type of ["mousedown", "mouseup"]) top_.addEventListener(type, e => e.button > 2 && e.preventDefault());  /* boutons latéraux */
top_.addEventListener("pointermove", e => {
  /* un bouton de plus, ou de moins, pendant qu'un autre est tenu : le navigateur en fait un mouvement */
  if (e.button >= 0) return onButton(e, e.buttons & ([1, 4, 2, 8, 16][e.button] || 0) ? 1 : 0);
  if (playing && freed) return;
  if (playing && relative()) { if (!raw) rawMove(e); return; }
  if (relative()) return send({t: "m", dx: Math.round(e.movementX), dy: Math.round(e.movementY)});
  if (locked()) {
    const b = box(top_);
    spot.x = clamp(spot.x + e.movementX / b.w); spot.y = clamp(spot.y + e.movementY / b.h);
  } else Object.assign(spot, inside(top_, e));
  if (fingering) finger("move"); else send({t: "a", ...spot});
  drawCursor();
});
top_.addEventListener("pointerdown", e => onButton(e, 1));
top_.addEventListener("pointerup", e => onButton(e, 0));
function onButton(e, d) {
  e.preventDefault();
  document.activeElement.blur();
  if (playing && freed) {  /* ce clic ne fait que reprendre la main */
    if (d) { freed = false; followAim(); }
    return;
  }
  if (aiming() && d && !locked()) grabMouse();
  if (playing) flushMove();  /* le clic part après le mouvement qui le précède */
  if (d && !locked()) { top_.setPointerCapture(e.pointerId); Object.assign(spot, inside(top_, e)); }
  const abs = !relative();
  if (e.button === 0 && (d ? asFinger() : fingering)) {
    if (d) { fingering = true; finger("down"); } else liftFinger();
    return;
  }
  if (abs) send({t: "a", ...spot});
  send({t: "b", b: e.button, d, abs});
}
addEventListener("contextmenu", e => e.target.tagName === "VIDEO" && e.preventDefault());
addEventListener("wheel", e => {
  if (e.target.tagName !== "VIDEO") return;
  e.preventDefault();
  if (playing && freed) return;
  wheelX += e.deltaX; wheelY += e.deltaY;
  const dx = Math.trunc(wheelX / 80), dy = Math.trunc(wheelY / 80);
  if (dx || dy) { send({t: "w", dx, dy}); wheelX -= dx * 80; wheelY -= dy * 80; }
}, {passive: false});

/* Écran du bas : un clic est un toucher */
const bottom = $("bottom");
let touching = null;  /* le pointeur qui touche : un seul doigt à la fois */
bottom.addEventListener("pointerdown", e => {
  e.preventDefault(); document.activeElement.blur();
  if (touching !== null) return;
  touching = e.pointerId; bottom.setPointerCapture(e.pointerId); send({t: "touch", p: "down", ...inside(bottom, e)});
});
bottom.addEventListener("pointermove", e => touching === e.pointerId && send({t: "touch", p: "move", ...inside(bottom, e)}));
for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) bottom.addEventListener(type, e => { if (touching === e.pointerId) { touching = null; send({t: "touch", p: "up", ...inside(bottom, e)}); } });

/* Boutons */
let lastSound = {}, soundWarned = false;
const checkSound = () => {  /* dire où le son s'arrête, une seule fois */
  if (soundWarned || $("audio").muted || !lastSound.way || !lastSound.on) return;
  if (!lastSound.flowing) { soundWarned = true; toast("La Thor ne fournit aucun son : active « Infos de performance » pour voir pourquoi"); }
};
/* le son n'est capté sur la Thor que si quelqu'un l'écoute ou le filme */
const tellSound = () => send({t: "sound", on: !$("audio").muted || !!recording});
const setSound = on => {
  const a = $("audio");
  a.muted = !on; soundWarned = false; tellSound();
  if (on) a.play().catch(e => toast("Le navigateur bloque le son : " + e.message));
  $("sound").classList.toggle("on", on); $("sound").title = on ? "Couper le son" : "Activer le son";
  $("sound").querySelector("use").setAttribute("href", on ? "#i-sound" : "#i-mute");
};
$("sound").onclick = () => setSound(!$("sound").classList.contains("on"));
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
    clearInterval(timer); clearInterval(painter); recording = null; tellSound();
    $("shotButton").classList.remove("on"); $("shotLabel").textContent = "Capture";
    $("record").firstChild.textContent = "Filmer";
    if (parts.length) download(new Blob(parts, {type}), name);
  };
  recorder.start(1000);
  recording = recorder; tellSound();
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
  const only = playing ? gameView : view;
  mark("view", "view", only);
  for (const name of ["top", "bottom"]) $(name).hidden = !shown.includes(name) || (only !== "both" && only !== name);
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
  if ((playing ? gameView : view) === b.dataset.view) return;
  if (playing) gameView = b.dataset.view; else { view = b.dataset.view; memory.set("view", view); }
  applyView(["top", "bottom"]); show();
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
  for (const t of ["textTab", "fileTab", "saveTab"]) $(t).hidden = t !== id;
  if (id === "saveTab") refreshSaves();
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
  fetch("/api/bye", {method: "POST", keepalive: true, headers: {"X-KVM": "1"}, body: JSON.stringify({page})});
addEventListener("pagehide", bye);
/* onglet caché depuis une minute, son coupé : la Thor arrête de filmer */
let away = 0, paused = false;
document.addEventListener("visibilitychange", () => {
  clearTimeout(away);
  if (document.hidden) away = setTimeout(() => {
    if (!pc || !document.querySelector("audio").muted) return;
    stopRecording(); bye(); pc.close(); pc = null; paused = true; clearTimeout(retry); status("En pause");
  }, 60000);
  else if (paused) { paused = false; connect(true).catch(fail); }
});
addEventListener("pageshow", e => e.persisted && connect(true).catch(fail));
addEventListener("resize", drawCursor);
$("full").onclick = async () => {
  if (document.fullscreenElement) return document.exitFullscreen();
  await $("app").requestFullscreen();
  if (navigator.keyboard && navigator.keyboard.lock) navigator.keyboard.lock().catch(() => {});  /* Alt+Tab, Échap… */
};
$("again").onclick = () => { closeMenus(); connect().catch(fail); };
$("codec").onchange = () => { $("codec").blur(); connect().catch(fail); };

/* Mode jeu */
const GAME = {gHeight: "720", gFps: "60", gRate: "12", gAuto: true, gFast: true, gHud: true, gMouse: "auto", gFull: false};
const isBox = id => $(id).type === "checkbox";
for (const id in GAME) {
  const kept = memory.get(id);
  if (isBox(id)) $(id).checked = kept === null ? GAME[id] : kept === "1"; else $(id).value = kept || GAME[id];
  $(id).onchange = () => {
    saveGame(); $(id).blur();
    if (id === "gMouse") followAim();
    if (playing && ["gHeight", "gFps", "gFast"].includes(id)) show();  /* pris tout de suite */
  };
}
function saveGame() {
  for (const id in GAME) memory.set(id, isBox(id) ? ($(id).checked ? "1" : "0") : $(id).value);
  $("gRateText").textContent = $("gRate").value + " Mb/s";
  $("hud").hidden = !playing || !$("gHud").checked;
}
$("gRate").oninput = saveGame;
saveGame();
const gameSettings = () => ({height: +$("gHeight").value, fps: +$("gFps").value, bitrate: $("gRate").value * 1e6, fast: $("gFast").checked});
async function grabMouse() {
  try { await top_.requestPointerLock({unadjustedMovement: true}); }  /* sans l'accélération de Windows ou macOS */
  catch { try { await top_.requestPointerLock(); } catch {} }
}
/* Le curseur du PC reste visible ; la souris n'est capturée que pour viser */
let grabbed = false, aimTold = false;
async function followAim() {
  if (aiming() && !locked()) {
    await grabMouse();
    grabbed = true;
    if (!aimTold) { aimTold = true; toast("Visée · deux fois Échap pour libérer la souris"); }
  } else if (!aiming() && locked() && grabbed) { grabbed = false; unlock(); }
  drawCursor();
}
function showPlaying() {
  $("app").classList.toggle("playing", playing);
  document.querySelector("[data-menu=play]").classList.toggle("on", playing);
  $("launch").textContent = playing ? "Quitter le mode jeu" : "Lancer le mode jeu";
  $("launch").classList.toggle("primary", !playing); $("launch").classList.toggle("danger", playing);
  saveGame(); applyView(["top", "bottom"]);
}
$("launch").onclick = () => {
  closeMenus(); releaseAll();
  if (playing) return stopGame();
  playing = true; hides = null; freed = aimTold = false;
  showPlaying(); setSound(true);
  show();  /* sans attendre le plein écran : le navigateur peut le refuser */
  if ($("gFull").checked && !document.fullscreenElement) $("full").onclick().catch(() => {});
  followAim();
};
function stopGame() {
  if (!playing) return;
  playing = grabbed = freed = false; releaseAll(); showPlaying();
  unlock();
  if (document.fullscreenElement && $("gFull").checked) document.exitFullscreen().catch(() => {});
  show();
}
let wasFull = false;
document.addEventListener("fullscreenchange", () => {
  /* Échap maintenu en plein écran : le navigateur le quitte, et la souris est rendue avec */
  if (wasFull && !document.fullscreenElement && playing && !freed && held.has(1)) freeMouse();
  wasFull = !!document.fullscreenElement;
  drawCursor();
});

/* Chaque seconde : le retard affiché, et le débit ajusté à ce que le réseau supporte */
let thorDelay = null, before = null, rateNow = 0, calm = 0, bestTrip = Infinity;
setInterval(async () => {
  if (!playing || !pc || pc.connectionState !== "connected") { before = null; rateNow = 0; bestTrip = Infinity; return; }
  const peer = pc, trip = await ping();
  let v = null;
  const seen = $(gameView === "bottom" ? "bottom" : "top").srcObject, id = seen && seen.getVideoTracks()[0].id;
  (await peer.getStats()).forEach(r => { if (r.type === "inbound-rtp" && r.kind === "video" && r.trackIdentifier === id) v = r; });
  if (!v || peer !== pc) return;
  const now = {at: performance.now(), bytes: v.bytesReceived, got: v.packetsReceived, lost: v.packetsLost, frames: v.framesDecoded,
               wait: v.jitterBufferDelay, out: v.jitterBufferEmittedCount, work: v.totalDecodeTime};
  const b = before; before = now;
  if (!b || now.frames < b.frames) return;
  const s = (now.at - b.at) / 1000, frames = now.frames - b.frames;
  const loss = (now.lost - b.lost) / Math.max(1, now.got - b.got + now.lost - b.lost);
  const buffer = 1000 * (now.wait - b.wait) / Math.max(1, now.out - b.out), decode = 1000 * (now.work - b.work) / Math.max(1, frames);
  if (trip !== null) bestTrip = Math.min(bestTrip, trip);
  const target = $("gRate").value * 1e6;
  if (!rateNow) rateNow = tuned ? tuned.bitrate : target;
  let next = rateNow;
  if ($("gAuto").checked) {
    if (loss > 0.02 || (trip !== null && trip > bestTrip + 40)) { next = Math.max(2e6, rateNow * 0.75); calm = 0; }
    else if (++calm >= 6 && rateNow < target) { next = Math.min(target, rateNow * 1.2); calm = 3; }
    else if (rateNow > target) next = target;
  } else next = target;
  if (next !== rateNow) { rateNow = next; send({t: "rate", v: Math.round(next)}); }
  const total = (thorDelay || 0) + (trip || 0) / 2 + buffer + decode;
  $("hud").textContent = `${v.frameHeight || 0}p · ${Math.round(frames / s)} i/s · ${((now.bytes - b.bytes) * 8 / s / 1e6).toFixed(1)} Mb/s · ` +
    `retard ≈ ${Math.round(total)} ms (Thor ${thorDelay === null ? "?" : Math.round(thorDelay)}, réseau ${trip === null ? "?" : (trip / 2).toFixed(1)}, ` +
    `navigateur ${Math.round(buffer + decode)})` + (loss > 0.001 ? ` · pertes ${(100 * loss).toFixed(1)} %` : "");
}, 1000);

/* Test de débit : ce que la liaison peut porter, son temps de réponse, et les réglages qui vont avec */
function advise(mbps, trip) {
  const room = mbps * 0.5;  /* de la marge : le Wi-Fi varie */
  const [height, fps, rate] = room >= 20 ? [1080, 60, Math.min(30, room)] : room >= 14 ? [900, 60, 14] :
    room >= 8 ? [720, 60, Math.min(12, room)] : [720, 30, Math.max(2, room)];
  const feel = trip === null ? "" : trip < 6 ? "réponse excellente" : trip < 15 ? "bonne réponse" : trip < 30 ? "réponse moyenne" :
    "réponse trop lente pour viser";
  return {height, fps, rate: Math.round(rate), feel};
}
$("speed").onclick = async () => {
  const box = $("speedResult"), title = box.firstChild, text = box.lastChild;
  box.hidden = false; title.textContent = "Test en cours…"; text.textContent = ""; $("speed").disabled = true;
  try {
    const trips = [];
    for (let i = 0; i < 20; i++) { const t = await ping(); if (t !== null) trips.push(t); await new Promise(r => setTimeout(r, 30)); }
    trips.sort((a, b) => a - b);
    const trip = trips.length ? trips[trips.length >> 1] : null;
    const answer = await fetch("/api/speed");
    if (!answer.ok) throw new Error("Code demandé");
    const reader = answer.body.getReader(), began = performance.now();
    let bytes = 0, counted = 0;
    for (;;) {
      const {done, value} = await reader.read();
      if (done) break;
      if (performance.now() - began > 500) { if (!counted) counted = performance.now(); else bytes += value.length; }  /* démarrage ignoré */
    }
    const mbps = bytes * 8 / Math.max(1, performance.now() - counted) / 1000, a = advise(mbps, trip);
    title.textContent = `${Math.round(mbps)} Mb/s · ${trip === null ? "?" : trip.toFixed(1)} ms`;
    text.textContent = `Conseillé et appliqué : ${a.height}p, ${a.fps} i/s, ${a.rate} Mb/s` + (a.feel ? ` · ${a.feel}` : "");
    $("gHeight").value = a.height; $("gFps").value = a.fps; $("gRate").value = a.rate; saveGame();
  } catch (e) { title.textContent = "Test impossible"; text.textContent = e.message; }
  $("speed").disabled = false;
};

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

/* Fichiers : on parcourt les dossiers de la Thor, on y prend et on y dépose */
const PLACES = {omnithor: "Échanges OmniThor", downloads: "Téléchargements", pictures: "Images", videos: "Vidéos",
                steam: "Captures d'écran Steam", home: "Dossier personnel", card: "Carte ou disque"};
let folder = null;  /* le dossier affiché */
const sizeText = n => n < 1e6 ? Math.ceil(n / 1e3) + " Ko" : n < 1e9 ? (n / 1e6).toFixed(1) + " Mo" : (n / 1e9).toFixed(2) + " Go";
const icon = id => {
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"), u = document.createElementNS("http://www.w3.org/2000/svg", "use");
  s.setAttribute("class", "i"); u.setAttribute("href", "#" + id); s.append(u); return s;
};
const make = (tag, props, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const fileLink = f => "/file?path=" + encodeURIComponent(f.path);
async function refreshFiles(dir) {
  let list;
  try { list = await api("/api/files?dir=" + encodeURIComponent(dir ?? (folder ? folder.path : ""))); }
  catch (e) {
    if (dir !== undefined || !folder) return toast(e.message);
    folder = null; return refreshFiles();  /* le dossier affiché n'existe plus */
  }
  folder = list;
  const inside = p => list.path === p.path || list.path.startsWith(p.path + "/");
  const here = list.places.filter(inside).sort((a, b) => b.path.length - a.path.length)[0];
  $("place").replaceChildren(...list.places.map(p => make("option", {value: p.path, selected: p === here,
    textContent: PLACES[p.id]}, ...(p.name ? [" " + p.name] : []))));
  $("where").textContent = here && list.path !== here.path ? list.path.slice(here.path.length + 1).split("/").join(" › ") : "";
  $("dropWhere").hidden = list.writable;
  const rows = list.entries.map(f => {
    if (!f.dir) return make("a", {className: "row", href: fileLink(f), download: f.name, title: f.name, translate: false}, icon("i-file"),
                            make("b", {textContent: f.name}), make("span", {textContent: sizeText(f.size)}));
    const open = make("button", {className: "row", title: f.name, translate: false, onclick: () => refreshFiles(f.path)}, icon("i-folder"), make("b", {textContent: f.name}));
    const all = make("a", {className: "get", href: fileLink(f), download: f.name + ".zip", title: "Télécharger tout le dossier"}, icon("i-down"));
    return make("div", {className: "pair"}, open, all);
  });
  if (list.parent && here && list.path !== here.path) rows.unshift(make("button", {className: "row", onclick: () => refreshFiles(list.parent)}, icon("i-back"), make("b", {textContent: "Dossier précédent"})));
  if (!list.entries.length) rows.push(make("p", {className: "hint", textContent: "Aucun fichier ici"}));
  $("files").replaceChildren(...rows);
}
/* Sauvegardes des jeux */
let saved = [];
const dayText = s => new Date(s * 1000).toLocaleString(document.documentElement.lang, {dateStyle: "medium", timeStyle: "short"});
async function askSaves(body, done) {
  document.querySelectorAll("#saveTab button").forEach(b => b.disabled = true);
  $("saveNote").textContent = body ? "Un instant…" : "";
  try { saved = await api("/api/saves", body); showSaves(); $("saveNote").textContent = done || ""; }
  catch (e) { $("saveNote").textContent = e.message; }
  document.querySelectorAll("#saveTab button").forEach(b => b.disabled = false);
}
const refreshSaves = () => askSaves();
const savedGame = () => saved.find(g => g.appid === $("saveGame").value);
function showSaves() {
  const chosen = $("saveGame").value || (saved.find(g => g.running) || saved[0] || {}).appid;
  $("saveGame").replaceChildren(...saved.map(g => make("option", {value: g.appid, textContent: g.name, selected: g.appid === chosen, translate: false})));
  const game = savedGame();
  $("saveMake").hidden = $("saveSend").hidden = !game;
  if (!game) return $("saveList").replaceChildren(make("p", {className: "hint", textContent: "Aucun jeu Windows installé"}));
  $("saveList").replaceChildren(...game.copies.map(c => {
    const button = (text, act) => make("button", {textContent: text, onclick: act});
    return make("div", {className: "copy"}, make("b", {textContent: dayText(c.time), translate: false}),
      make("span", {}, sizeText(c.size), ...(c.before ? [" · ", make("i", {textContent: "état d'avant une remise en place"})] : [])),
      make("div", {className: "do"},
        button("Télécharger", () => { const a = make("a", {href: `/save?appid=${game.appid}&id=${c.id}`, download: ""}); a.click(); }),
        button("Remettre", () => confirm("Remettre ces sauvegardes ? L'état actuel est copié avant, tu pourras y revenir.") &&
          askSaves({do: "restore", appid: game.appid, id: c.id}, "Remises en place")),
        button("Effacer", () => confirm("Effacer cette copie ?") && askSaves({do: "delete", appid: game.appid, id: c.id}, ""))));
  }));
  if (!game.copies.length) $("saveList").append(make("p", {className: "hint", textContent: "Aucune copie pour ce jeu"}));
}
$("saveGame").onchange = () => { $("saveGame").blur(); $("saveNote").textContent = ""; showSaves(); };
$("saveReload").onclick = refreshSaves;
$("saveMake").onclick = () => askSaves({do: "make", appid: $("saveGame").value}, "Copie faite");
$("saveSend").onclick = () => $("savePick").click();
$("savePick").onchange = async () => {
  const file = $("savePick").files[0], appid = $("saveGame").value; $("savePick").value = "";
  if (!file) return;
  $("saveNote").textContent = "Un instant…";
  try {
    const r = await fetch("/api/save-upload?appid=" + appid, {method: "POST", headers: {"X-KVM": "1"}, body: file}), data = await r.json();
    if (!r.ok) throw new Error(data.error);
    saved = data; showSaves(); $("saveNote").textContent = "Copie reçue : touche « Remettre » pour l'utiliser";
  } catch (e) { $("saveNote").textContent = e.message; }
};
$("place").onchange = () => { $("place").blur(); refreshFiles($("place").value); };
$("reload").onclick = () => refreshFiles();
function upload(file) {
  return new Promise((ok, no) => {
    const x = new XMLHttpRequest();
    const dir = folder && folder.writable ? "&dir=" + encodeURIComponent(folder.path) : "";
    x.open("POST", "/api/upload?name=" + encodeURIComponent(file.name) + dir);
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
    if (folder && !folder.writable) folder = null;  /* parti dans le dossier d'échange : on le montre */
    $("progress").textContent = "Envoyé sur la Thor";
  } catch (e) { $("progress").textContent = e.message; }
  refreshFiles();
}
$("drop").onclick = () => $("pick").click();
$("pick").onchange = () => { const files = [...$("pick").files]; $("pick").value = ""; uploadAll(files); };  /* vidé : le même fichier peut repartir */
addEventListener("dragover", e => { e.preventDefault(); $("drop").classList.add("over"); });
addEventListener("dragleave", e => e.relatedTarget || $("drop").classList.remove("over"));
addEventListener("drop", e => { e.preventDefault(); $("drop").classList.remove("over"); uploadAll(e.dataTransfer.files); });
</script></body></html>
"""
