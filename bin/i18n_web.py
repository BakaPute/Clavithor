"""Traduction de la page web de l'IPKVM : anglais, espagnol, allemand, italien (la page est écrite en français)."""
from __future__ import annotations

import json

ORDER = ("en", "es", "de", "it")
TEXTS = {
    "Tape le code affiché sur l'écran du bas de la Thor": ("Type the code shown on the Thor's bottom screen", "Escribe el código de la pantalla inferior de la Thor", "Gib den Code vom unteren Bildschirm der Thor ein", "Digita il codice sullo schermo inferiore della Thor"),
    "Se connecter": ("Sign in", "Conectar", "Anmelden", "Accedi"),
    "Connexion…": ("Connecting…", "Conectando…", "Verbinden…", "Connessione…"),
    "Reconnexion…": ("Reconnecting…", "Reconectando…", "Neu verbinden…", "Riconnessione…"),
    "Connecté · mode bureau": ("Connected · Desktop Mode", "Conectado · modo escritorio", "Verbunden · Desktopmodus", "Connesso · modalità desktop"),
    "Connecté · mode jeu": ("Connected · Game Mode", "Conectado · modo juego", "Verbunden · Spielmodus", "Connesso · modalità gioco"),
    "La Thor ne répond pas…": ("The Thor is not responding…", "La Thor no responde…", "Die Thor antwortet nicht…", "La Thor non risponde…"),
    "Déconnecté": ("Disconnected", "Desconectado", "Getrennt", "Disconnesso"),
    "En pause": ("Paused", "En pausa", "Pausiert", "In pausa"),
    "Haut": ("Top", "Arriba", "Oben", "Sopra"),
    "Les deux": ("Both", "Las dos", "Beide", "Entrambi"),
    "Bas": ("Bottom", "Abajo", "Unten", "Sotto"),
    "Écrans affichés": ("Screens shown", "Pantallas mostradas", "Angezeigte Bildschirme", "Schermi mostrati"),
    "Souris": ("Mouse", "Ratón", "Maus", "Mouse"),
    "Son": ("Sound", "Sonido", "Ton", "Audio"),
    "Touches": ("Keys", "Teclas", "Tasten", "Tasti"),
    "Capture": ("Capture", "Captura", "Aufnahme", "Cattura"),
    "Partage": ("Share", "Compartir", "Teilen", "Condividi"),
    "Plein écran": ("Fullscreen", "Pantalla completa", "Vollbild", "Schermo intero"),
    "Réglages": ("Settings", "Ajustes", "Einstellungen", "Impostazioni"),
    "Capturer la souris (maintenir Échap pour la libérer)": ("Capture the mouse (hold Esc to release it)", "Capturar el ratón (mantén Esc para soltarlo)", "Maus einfangen (Esc halten zum Lösen)", "Cattura il mouse (tieni Esc per liberarlo)"),
    "Activer le son": ("Turn sound on", "Activar sonido", "Ton einschalten", "Attiva audio"),
    "Couper le son": ("Turn sound off", "Silenciar", "Ton ausschalten", "Disattiva audio"),
    "Raccourcis de la console": ("Console shortcuts", "Atajos de la consola", "Kurzbefehle der Konsole", "Scorciatoie della console"),
    "Enregistrer l'image de la console sur ce PC": ("Save the console's picture on this PC", "Guardar la imagen de la consola en este PC", "Bild der Konsole auf diesem PC speichern", "Salva l'immagine della console su questo PC"),
    "Texte et fichiers": ("Text and files", "Texto y archivos", "Text und Dateien", "Testo e file"),
    "Menu Steam": ("Steam menu", "Menú Steam", "Steam-Menü", "Menu Steam"),
    "Menu rapide": ("Quick menu", "Menú rápido", "Schnellmenü", "Menu rapido"),
    "Changer de fenêtre": ("Switch window", "Cambiar de ventana", "Fenster wechseln", "Cambia finestra"),
    "Touche Windows": ("Windows key", "Tecla Windows", "Windows-Taste", "Tasto Windows"),
    "Photo de l'écran": ("Screenshot", "Foto de pantalla", "Bildschirmfoto", "Foto dello schermo"),
    "Filmer": ("Record", "Grabar", "Filmen", "Registra"),
    "vidéo": ("video", "vídeo", "Video", "video"),
    "Arrêter le film": ("Stop recording", "Parar grabación", "Aufnahme stoppen", "Ferma registrazione"),
    "Film en cours": ("Recording", "Grabando", "Aufnahme läuft", "Registrazione in corso"),
    "Film en cours · garde cet onglet à l'écran": ("Recording · keep this tab visible", "Grabando · deja esta pestaña visible", "Aufnahme läuft · Tab sichtbar lassen", "Registrazione · tieni visibile la scheda"),
    "Pas encore d'image": ("No picture yet", "Todavía no hay imagen", "Noch kein Bild", "Ancora nessuna immagine"),
    "Disposition": ("Layout", "Disposición", "Anordnung", "Disposizione"),
    "Empilés": ("Stacked", "Apiladas", "Gestapelt", "Sovrapposti"),
    "Côte à côte": ("Side by side", "Lado a lado", "Nebeneinander", "Affiancati"),
    "Pour viser dans un jeu : le curseur n'est alors pas dessiné ici": ("For aiming in games: the cursor is then not drawn here", "Para apuntar en juegos: el cursor no se dibuja aquí", "Zum Zielen im Spiel: der Zeiger wird dann hier nicht gezeichnet", "Per mirare nei giochi: il cursore non viene disegnato qui"),
    "Souris de jeu": ("Game mouse", "Ratón de juego", "Spielmaus", "Mouse da gioco"),
    "Interface Steam : tirer avec le bouton gauche fait défiler, comme sur l'écran tactile": ("Steam interface: left-button drag scrolls, like on the touchscreen", "Interfaz de Steam: arrastrar con el botón izquierdo desplaza, como en la pantalla táctil", "Steam-Oberfläche: Ziehen mit links scrollt wie auf dem Touchscreen", "Interfaccia Steam: trascinare col tasto sinistro scorre, come sul touchscreen"),
    "Glisser comme au doigt": ("Drag like a finger", "Arrastrar como con el dedo", "Ziehen wie mit dem Finger", "Trascina come col dito"),
    "Vidéo": ("Video", "Vídeo", "Video", "Video"),
    "Matérielle": ("Hardware", "Por hardware", "Hardware", "Hardware"),
    "Compatible": ("Compatible", "Compatible", "Kompatibel", "Compatibile"),
    "Infos de performance": ("Performance info", "Datos de rendimiento", "Leistungsdaten", "Dati prestazioni"),
    "Reconnecter": ("Reconnect", "Reconectar", "Neu verbinden", "Riconnetti"),
    "Ferme le contrôle à distance sur la Thor": ("Closes remote control on the Thor", "Cierra el control remoto en la Thor", "Beendet die Fernsteuerung auf der Thor", "Chiude il controllo remoto sulla Thor"),
    "Arrêter l'IPKVM": ("Stop the IPKVM", "Parar el IPKVM", "IPKVM beenden", "Ferma l'IPKVM"),
    "Glisse pour changer la taille des écrans (double clic : par défaut)": ("Drag to resize the screens (double click: default)", "Arrastra para cambiar el tamaño (doble clic: por defecto)", "Ziehen ändert die Größe (Doppelklick: Standard)", "Trascina per ridimensionare (doppio clic: predefinito)"),
    "Texte": ("Text", "Texto", "Text", "Testo"),
    "Fichiers": ("Files", "Archivos", "Dateien", "File"),
    "Colle ou écris ton texte ici": ("Paste or type your text here", "Pega o escribe tu texto aquí", "Text hier einfügen oder schreiben", "Incolla o scrivi qui il testo"),
    "Texte à envoyer": ("Text to send", "Texto a enviar", "Zu sendender Text", "Testo da inviare"),
    "Taper sur la Thor": ("Type on the Thor", "Escribir en la Thor", "Auf der Thor tippen", "Digita sulla Thor"),
    "Copier sur la Thor": ("Copy to the Thor", "Copiar a la Thor", "Auf die Thor kopieren", "Copia sulla Thor"),
    "Récupérer depuis la Thor": ("Fetch from the Thor", "Traer desde la Thor", "Von der Thor holen", "Prendi dalla Thor"),
    "Glisse des fichiers ici": ("Drop files here", "Suelta archivos aquí", "Dateien hier ablegen", "Trascina qui i file"),
    "ou clique pour choisir": ("or click to choose", "o haz clic para elegir", "oder klicken zum Wählen", "o clicca per scegliere"),
    "Dossier Téléchargements/Clavithor de la Thor": ("Thor folder Downloads/Clavithor", "Carpeta Descargas/Clavithor de la Thor", "Ordner Downloads/Clavithor der Thor", "Cartella Download/Clavithor della Thor"),
    "Souris capturée · maintiens Échap pour la libérer": ("Mouse captured · hold Esc to release it", "Ratón capturado · mantén Esc para soltarlo", "Maus eingefangen · Esc halten zum Lösen", "Mouse catturato · tieni Esc per liberarlo"),
    "Arrêter le contrôle à distance ? Il faudra le réactiver sur la Thor.": ("Stop remote control? You will have to turn it on again on the Thor.", "¿Parar el control remoto? Habrá que activarlo de nuevo en la Thor.", "Fernsteuerung beenden? Danach auf der Thor neu einschalten.", "Fermare il controllo remoto? Andrà riattivato sulla Thor."),
    "IPKVM arrêté": ("IPKVM stopped", "IPKVM detenido", "IPKVM beendet", "IPKVM fermato"),
    "Saisie en cours…": ("Typing…", "Escribiendo…", "Wird getippt…", "Digitazione…"),
    "Texte tapé": ("Text typed", "Texto escrito", "Text getippt", "Testo digitato"),
    "Copié sur la Thor": ("Copied to the Thor", "Copiado a la Thor", "Auf die Thor kopiert", "Copiato sulla Thor"),
    "Presse-papiers indisponible en mode jeu : utilise « Taper »": ("No clipboard in Game Mode: use “Type”", "Sin portapapeles en modo juego: usa «Escribir»", "Keine Zwischenablage im Spielmodus: „Tippen“ nutzen", "Appunti non disponibili in modalità gioco: usa «Digita»"),
    "Presse-papiers de la Thor illisible": ("Cannot read the Thor's clipboard", "No se puede leer el portapapeles de la Thor", "Zwischenablage der Thor nicht lesbar", "Appunti della Thor illeggibili"),
    "Copié aussi sur ce PC": ("Also copied to this PC", "Copiado también en este PC", "Auch auf diesen PC kopiert", "Copiato anche su questo PC"),
    "Texte récupéré": ("Text fetched", "Texto recuperado", "Text geholt", "Testo recuperato"),
    "Envoi interrompu": ("Upload interrupted", "Envío interrumpido", "Übertragung abgebrochen", "Invio interrotto"),
    "Envoyé dans Téléchargements/Clavithor": ("Sent to Downloads/Clavithor", "Enviado a Descargas/Clavithor", "Nach Downloads/Clavithor gesendet", "Inviato in Download/Clavithor"),
    "Code incorrect": ("Wrong code", "Código incorrecto", "Falscher Code", "Codice errato"),
    "Accès réservé au réseau local": ("Local network only", "Solo red local", "Nur im lokalen Netz", "Solo rete locale"),
    "fichier trop grand (4 Go au plus)": ("file too large (4 GB at most)", "archivo demasiado grande (máx. 4 GB)", "Datei zu groß (höchstens 4 GB)", "file troppo grande (max 4 GB)"),
    "pas assez de place sur la Thor": ("not enough space on the Thor", "no hay espacio en la Thor", "nicht genug Platz auf der Thor", "spazio insufficiente sulla Thor"),
}
# morceaux de phrases composées (mesures et messages)
PARTS = {
    "Enregistré dans tes téléchargements : ": ("Saved to your downloads: ", "Guardado en tus descargas: ", "In Downloads gespeichert: ", "Salvato nei download: "),
    " caractère(s) impossibles à taper": (" character(s) could not be typed", " carácter(es) imposibles de escribir", " Zeichen nicht tippbar", " carattere/i non digitabili"),
    "Trop d'essais : attends ": ("Too many attempts: wait ", "Demasiados intentos: espera ", "Zu viele Versuche: warte ", "Troppi tentativi: attendi "),
    "Images/s · capture : ": ("FPS · capture: ", "FPS · captura: ", "FPS · Aufnahme: ", "FPS · cattura: "),
    " · envoi : ": (" · sent: ", " · envío: ", " · gesendet: ", " · inviati: "),
    " · reçu : ": (" · received: ", " · recibido: ", " · empfangen: ", " · ricevuti: "),
    " · pointeur relatif": (" · relative pointer", " · puntero relativo", " · relativer Zeiger", " · puntatore relativo"),
    " · pointeur : ": (" · pointer: ", " · puntero: ", " · Zeiger: ", " · puntatore: "),
    "haut ": ("top ", "arriba ", "oben ", "sopra "),
    "bas ": ("bottom ", "abajo ", "unten ", "sotto "),
}

SCRIPT = """<script>
(() => {
  const [texts, parts] = %s;
  const T = s => {
    const key = s.trim().replace(/\\s+/g, " ");
    if (Object.hasOwn(texts, key)) return s.replace(s.trim(), () => texts[key]);
    for (const [from, to] of parts) if (s.includes(from)) s = s.split(from).join(to);
    return s;
  };
  const skip = n => n.parentElement && n.parentElement.closest("textarea, script, style, #files");
  const walk = node => {
    if (node.nodeType === 3) {
      if (!skip(node)) { const t = T(node.data); if (t !== node.data) node.data = t; }
      return;
    }
    if (node.nodeType !== 1 || node.matches("script, style, #files")) return;
    for (const a of ["title", "placeholder", "aria-label"]) {
      const v = node.getAttribute(a);
      if (v && T(v) !== v) node.setAttribute(a, T(v));
    }
    node.childNodes.forEach(walk);
  };
  new MutationObserver(list => list.forEach(m => m.type === "childList" ? m.addedNodes.forEach(walk) : walk(m.target)))
    .observe(document.body, {subtree: true, childList: true, characterData: true, attributeFilter: ["title"]});
  walk(document.body);
  const ask = window.confirm;
  window.confirm = m => ask.call(window, T(m));
})();
</script>"""


def translate(page: str, lang: str) -> str:
    """La page, avec de quoi la traduire dans le navigateur. Inchangée en français."""
    if lang not in ORDER:
        return page
    column = ORDER.index(lang)
    tables = [{k: v[column] for k, v in TEXTS.items()}, [[k, v[column]] for k, v in PARTS.items()]]
    data = json.dumps(tables, ensure_ascii=False).replace("</", "<\\/")
    return page.replace('<html lang="fr">', f'<html lang="{lang}">', 1).replace("</body>", SCRIPT % data + "</body>", 1)
