"""Traduction de la page web de l'IPKVM : anglais, espagnol, allemand, italien (la page est écrite en français)."""
from __future__ import annotations

import json

ORDER = ("en", "es", "de", "it")
TEXTS = {
    "Le jeu est en train d'enregistrer : recommence dans un instant": ("The game is saving: try again in a moment", "El juego está guardando: vuelve a intentarlo en un momento", "Das Spiel speichert gerade: gleich nochmal versuchen", "Il gioco sta salvando: riprova tra un istante"),
    "Copie abîmée ou disque plein : rien n'a été changé": ("Damaged copy or full disk: nothing was changed", "Copia dañada o disco lleno: no se ha cambiado nada", "Kopie beschädigt oder Speicher voll: nichts wurde geändert", "Copia danneggiata o disco pieno: non è cambiato nulla"),
    "Ce zip est abîmé": ("This zip is damaged", "Este zip está dañado", "Dieses ZIP ist beschädigt", "Questo zip è danneggiato"),
    "Jeu inconnu": ("Unknown game", "Juego desconocido", "Unbekanntes Spiel", "Gioco sconosciuto"),
    "Parties": ("Saves", "Partidas", "Spielstände", "Salvataggi"),
    "Copie les sauvegardes d'un jeu, garde-les sur ce PC, ou reviens en arrière": ("Copy a game's saves, keep them on this PC, or go back", "Copia las partidas de un juego, guárdalas en este PC o vuelve atrás", "Spielstände kopieren, auf diesem PC sichern oder zurückgehen", "Copia i salvataggi di un gioco, tienili su questo PC o torna indietro"),
    "Jeu": ("Game", "Juego", "Spiel", "Gioco"),
    "Copier les sauvegardes maintenant": ("Copy the saves now", "Copiar las partidas ahora", "Spielstände jetzt kopieren", "Copia i salvataggi ora"),
    "Envoyer une copie depuis ce PC": ("Send a copy from this PC", "Enviar una copia desde este PC", "Kopie von diesem PC senden", "Invia una copia da questo PC"),
    "Un instant…": ("One moment…", "Un momento…", "Einen Moment…", "Un attimo…"),
    "Aucun jeu Windows installé": ("No Windows game installed", "Ningún juego de Windows instalado", "Kein Windows-Spiel installiert", "Nessun gioco Windows installato"),
    "état d'avant une remise en place": ("state before a restore", "estado anterior a una restauración", "Stand vor dem Zurücksetzen", "stato prima di un ripristino"),
    "Télécharger": ("Download", "Descargar", "Herunterladen", "Scarica"),
    "Remettre": ("Restore", "Restaurar", "Zurücksetzen", "Ripristina"),
    "Effacer": ("Delete", "Borrar", "Löschen", "Elimina"),
    "Remettre ces sauvegardes ? L'état actuel est copié avant, tu pourras y revenir.": ("Restore these saves? The current state is copied first, so you can come back to it.", "¿Restaurar estas partidas? Antes se copia el estado actual, podrás volver a él.", "Diese Spielstände laden? Der jetzige Stand wird vorher kopiert.", "Ripristinare questi salvataggi? Prima viene copiato lo stato attuale, potrai tornarci."),
    "Effacer cette copie ?": ("Delete this copy?", "¿Borrar esta copia?", "Diese Kopie löschen?", "Eliminare questa copia?"),
    "Remises en place": ("Restored", "Restauradas", "Zurückgesetzt", "Ripristinati"),
    "Copie faite": ("Copy made", "Copia hecha", "Kopie erstellt", "Copia fatta"),
    "Aucune copie pour ce jeu": ("No copy for this game", "Ninguna copia de este juego", "Keine Kopie für dieses Spiel", "Nessuna copia per questo gioco"),
    "Copie reçue : touche « Remettre » pour l'utiliser": ("Copy received: press “Restore” to use it", "Copia recibida: pulsa «Restaurar» para usarla", "Kopie erhalten: „Zurücksetzen“ drücken", "Copia ricevuta: premi «Ripristina» per usarla"),
    "Aucune sauvegarde trouvée pour ce jeu": ("No save found for this game", "Ninguna partida encontrada para este juego", "Keine Spielstände gefunden", "Nessun salvataggio trovato per questo gioco"),
    "Les fichiers de ce jeu dépassent 2 Go : ce ne sont pas que des sauvegardes": ("This game's files exceed 2 GB: they are not just saves", "Los archivos de este juego superan 2 GB: no son solo partidas", "Über 2 GB Dateien: nicht nur Spielstände", "I file di questo gioco superano 2 GB: non sono solo salvataggi"),
    "Ce zip n'est pas une copie de sauvegardes": ("This zip is not a copy of saves", "Este zip no es una copia de partidas", "Dieses Zip ist keine Spielstand-Kopie", "Questo zip non è una copia di salvataggi"),
    "Copie introuvable": ("Copy not found", "Copia no encontrada", "Kopie nicht gefunden", "Copia non trovata"),
    "Ferme d'abord le jeu": ("Close the game first", "Cierra primero el juego", "Erst das Spiel schließen", "Chiudi prima il gioco"),
    "Lance le jeu une fois sur cette Thor, puis recommence": ("Start the game once on this Thor, then try again", "Inicia el juego una vez en esta Thor y vuelve a intentarlo", "Spiel einmal auf dieser Thor starten, dann nochmal", "Avvia il gioco una volta su questa Thor, poi riprova"),
    "Visée · deux fois Échap pour libérer la souris": ("Aiming · press Esc twice to release the mouse", "Puntería · pulsa Esc dos veces para soltar el ratón", "Zielen · zweimal Esc gibt die Maus frei", "Mira · premi Esc due volte per liberare il mouse"),
    "Souris libérée · clique dans l'image pour reprendre": ("Mouse released · click the picture to resume", "Ratón suelto · haz clic en la imagen para seguir", "Maus frei · zum Weiterspielen ins Bild klicken", "Mouse liberato · fai clic nell'immagine per riprendere"),
    "Échap va au jeu ; deux fois de suite, il libère la souris.": ("Esc goes to the game; pressed twice, it releases the mouse.", "Esc va al juego; pulsado dos veces, suelta el ratón.", "Esc geht ans Spiel; zweimal gedrückt gibt es die Maus frei.", "Esc va al gioco; premuto due volte libera il mouse."),
    "Échanges OmniThor": ("OmniThor exchange", "Intercambio OmniThor", "OmniThor-Austausch", "Scambio OmniThor"),
    "Téléchargements": ("Downloads", "Descargas", "Downloads", "Download"),
    "Images": ("Pictures", "Imágenes", "Bilder", "Immagini"),
    "Vidéos": ("Videos", "Vídeos", "Videos", "Video"),
    "Captures d'écran Steam": ("Steam screenshots", "Capturas de Steam", "Steam-Screenshots", "Screenshot di Steam"),
    "Dossier personnel": ("Home folder", "Carpeta personal", "Persönlicher Ordner", "Cartella personale"),
    "Carte ou disque": ("Card or drive", "Tarjeta o disco", "Karte oder Laufwerk", "Scheda o disco"),
    "Télécharger tout le dossier": ("Download the whole folder", "Descargar toda la carpeta", "Ganzen Ordner herunterladen", "Scarica tutta la cartella"),
    "Dossier précédent": ("Previous folder", "Carpeta anterior", "Vorheriger Ordner", "Cartella precedente"),
    "Aucun fichier ici": ("No files here", "No hay archivos aquí", "Keine Dateien hier", "Nessun file qui"),
    "Envoyé sur la Thor": ("Sent to the Thor", "Enviado a la Thor", "An die Thor gesendet", "Inviato alla Thor"),
    "Les envois iront dans Téléchargements/OmniThor": ("Files you send will go to Downloads/OmniThor", "Los envíos irán a Descargas/OmniThor", "Gesendete Dateien landen in Downloads/OmniThor", "Gli invii andranno in Download/OmniThor"),
    "Dossier de la Thor": ("Thor folder", "Carpeta de la Thor", "Ordner der Thor", "Cartella della Thor"),
    "Actualiser": ("Refresh", "Actualizar", "Aktualisieren", "Aggiorna"),
    "Clique sur un fichier pour le télécharger sur ce PC": ("Click a file to download it to this PC", "Haz clic en un archivo para descargarlo en este PC", "Datei anklicken, um sie auf diesen PC zu laden", "Fai clic su un file per scaricarlo su questo PC"),
    "Dossier introuvable": ("Folder not found", "Carpeta no encontrada", "Ordner nicht gefunden", "Cartella non trovata"),
    "Dossier protégé": ("Protected folder", "Carpeta protegida", "Geschützter Ordner", "Cartella protetta"),
    "Image arrêtée : je la relance": ("Picture stopped: restarting it", "Imagen detenida: la reinicio", "Bild steht: wird neu gestartet", "Immagine ferma: la riavvio"),
    "L'écran de la Thor est immobile : clique dessus pour réveiller l'image": ("The Thor's screen is still: click on it to wake the picture", "La pantalla de la Thor está inmóvil: haz clic en ella para despertar la imagen", "Der Bildschirm der Thor steht still: anklicken, um das Bild zu wecken", "Lo schermo della Thor è fermo: fai clic per risvegliare l'immagine"),
    "Ouvert ailleurs": ("Open elsewhere", "Abierto en otra parte", "Woanders geöffnet", "Aperto altrove"),
    "OmniThor est ouvert dans une autre fenêtre : clique sur Reconnecter pour revenir ici": ("OmniThor is open in another window: click Reconnect to come back here", "OmniThor está abierto en otra ventana: pulsa Reconectar para volver aquí", "OmniThor ist in einem anderen Fenster offen: Neu verbinden, um hierher zurückzukehren", "OmniThor è aperto in un'altra finestra: premi Riconnetti per tornare qui"),
    "Pas d'image de la Thor": ("No picture from the Thor", "Sin imagen de la Thor", "Kein Bild von der Thor", "Nessuna immagine dalla Thor"),
    "Quitter : Ctrl+Alt+Maj+Q. Curseur ou visée : Ctrl+Alt+Maj+M.": ("Leave: Ctrl+Alt+Shift+Q. Cursor or aiming: Ctrl+Alt+Shift+M.", "Salir: Ctrl+Alt+Mayús+Q. Cursor o puntería: Ctrl+Alt+Mayús+M.", "Beenden: Strg+Alt+Umschalt+Q. Zeiger oder Zielen: Strg+Alt+Umschalt+M.", "Esci: Ctrl+Alt+Maiusc+Q. Cursore o mira: Ctrl+Alt+Maiusc+M."),
    "Quitter le mode jeu": ("Leave game mode", "Salir del modo juego", "Spielmodus beenden", "Esci dalla modalità gioco"),
    "Automatique": ("Automatic", "Automático", "Automatisch", "Automatico"),
    "Curseur visible": ("Visible cursor", "Cursor visible", "Sichtbarer Zeiger", "Cursore visibile"),
    "Visée": ("Aiming", "Puntería", "Zielen", "Mira"),
    "Automatique : le curseur se voit, et la visée s'active quand le jeu cache le sien": ("Automatic: the cursor is visible, and aiming turns on when the game hides its own", "Automático: el cursor se ve, y la puntería se activa cuando el juego oculta el suyo", "Automatisch: der Zeiger ist sichtbar, Zielen beginnt, wenn das Spiel seinen ausblendet", "Automatico: il cursore è visibile, e la mira si attiva quando il gioco nasconde il suo"),
    "Plein écran au lancement": ("Fullscreen at start", "Pantalla completa al iniciar", "Beim Start Vollbild", "Schermo intero all'avvio"),
    "Jouer": ("Play", "Jugar", "Spielen", "Gioca"),
    "Jouer au clavier et à la souris, avec le moins de retard possible": ("Play with keyboard and mouse, with as little delay as possible", "Jugar con teclado y ratón, con el menor retraso posible", "Mit Tastatur und Maus spielen, mit möglichst wenig Verzögerung", "Gioca con tastiera e mouse, con il minimo ritardo"),
    "Définition": ("Resolution", "Resolución", "Auflösung", "Risoluzione"),
    "Images par seconde": ("Frames per second", "Imágenes por segundo", "Bilder pro Sekunde", "Fotogrammi al secondo"),
    "Débit": ("Bitrate", "Tasa de bits", "Bitrate", "Bitrate"),
    "Débit automatique": ("Automatic bitrate", "Tasa automática", "Automatische Bitrate", "Bitrate automatico"),
    "Baisse le débit quand le réseau sature, puis le remonte": ("Lowers the bitrate when the network is congested, then raises it again", "Baja la tasa cuando la red se satura y luego la sube", "Senkt die Bitrate bei überlastetem Netz und hebt sie danach wieder an", "Riduce il bitrate quando la rete è satura, poi lo rialza"),
    "Capture rapide": ("Fast capture", "Captura rápida", "Schnelle Aufnahme", "Cattura rapida"),
    "La puce graphique de la Thor prépare l'image. À couper si les couleurs sont fausses": ("The Thor's GPU prepares the picture. Turn off if the colours are wrong", "La GPU de la Thor prepara la imagen. Desactívalo si los colores son incorrectos", "Die GPU der Thor bereitet das Bild auf. Bei falschen Farben ausschalten", "La GPU della Thor prepara l'immagine. Disattiva se i colori sono sbagliati"),
    "Afficher le retard": ("Show the delay", "Mostrar el retraso", "Verzögerung anzeigen", "Mostra il ritardo"),
    "Tester le débit": ("Test the connection", "Probar la conexión", "Verbindung testen", "Prova la connessione"),
    "Test en cours…": ("Testing…", "Probando…", "Test läuft…", "Test in corso…"),
    "Test impossible": ("Test failed", "Prueba imposible", "Test nicht möglich", "Test non riuscito"),
    "Lancer le mode jeu": ("Start game mode", "Iniciar el modo juego", "Spielmodus starten", "Avvia la modalità gioco"),
    "La Thor ne fournit aucun son : active « Infos de performance » pour voir pourquoi": ("The Thor provides no sound: turn on “Performance info” to see why", "La Thor no da sonido: activa «Datos de rendimiento» para ver por qué", "Die Thor liefert keinen Ton: „Leistungsdaten“ zeigt den Grund", "La Thor non fornisce audio: attiva «Dati prestazioni» per capire perché"),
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
    "Code incorrect": ("Wrong code", "Código incorrecto", "Falscher Code", "Codice errato"),
    "Accès réservé au réseau local": ("Local network only", "Solo red local", "Nur im lokalen Netz", "Solo rete locale"),
    "fichier trop grand (4 Go au plus)": ("file too large (4 GB at most)", "archivo demasiado grande (máx. 4 GB)", "Datei zu groß (höchstens 4 GB)", "file troppo grande (max 4 GB)"),
    "pas assez de place sur la Thor": ("not enough space on the Thor", "no hay espacio en la Thor", "nicht genug Platz auf der Thor", "spazio insufficiente sulla Thor"),
}
# morceaux de phrases composées (mesures et messages)
PARTS = {
    "capture refusée": ("capture refused", "captura rechazada", "Aufnahme abgelehnt", "cattura rifiutata"),
    "Aucun écran à capturer pour le moment": ("No screen to capture right now", "Ninguna pantalla que capturar por ahora", "Zurzeit kein Bildschirm aufzunehmen", "Nessuno schermo da catturare al momento"),
    "Canal de saisie impossible à créer": ("Could not create the input channel", "No se pudo crear el canal de entrada", "Eingabekanal konnte nicht erstellt werden", "Impossibile creare il canale di input"),
    "La connexion vidéo ne répond pas": ("The video connection does not answer", "La conexión de vídeo no responde", "Die Videoverbindung antwortet nicht", "La connessione video non risponde"),
    "Offre WebRTC impossible": ("WebRTC offer failed", "Oferta WebRTC imposible", "WebRTC-Angebot fehlgeschlagen", "Offerta WebRTC impossibile"),
    "Partage d'écran refusé ou sans réponse sur la Thor": ("Screen sharing refused or not answered on the Thor", "Pantalla compartida rechazada o sin respuesta en la Thor", "Bildschirmfreigabe auf der Thor abgelehnt oder ohne Antwort", "Condivisione schermo rifiutata o senza risposta sulla Thor"),
    "réponse SDP illisible": ("unreadable SDP answer", "respuesta SDP ilegible", "unlesbare SDP-Antwort", "risposta SDP illeggibile"),
    " · son : coupé": (" · sound: off", " · sonido: apagado", " · Ton: aus", " · audio: spento"),
    "Le navigateur bloque le son : ": ("The browser blocks the sound: ", "El navegador bloquea el sonido: ", "Der Browser blockiert den Ton: ", "Il browser blocca l'audio: "),
    "Conseillé et appliqué : ": ("Recommended and applied: ", "Recomendado y aplicado: ", "Empfohlen und übernommen: ", "Consigliato e applicato: "),
    "réponse excellente": ("excellent response", "respuesta excelente", "ausgezeichnete Reaktion", "risposta eccellente"),
    "bonne réponse": ("good response", "buena respuesta", "gute Reaktion", "buona risposta"),
    "réponse moyenne": ("average response", "respuesta media", "mittlere Reaktion", "risposta media"),
    "réponse trop lente pour viser": ("response too slow for aiming", "respuesta demasiado lenta para apuntar", "zu langsam zum Zielen", "risposta troppo lenta per mirare"),
    " i/s": (" fps", " fps", " fps", " fps"),
    "retard ≈ ": ("delay ≈ ", "retraso ≈ ", "Verzögerung ≈ ", "ritardo ≈ "),
    ", réseau ": (", network ", ", red ", ", Netz ", ", rete "),
    ", navigateur ": (", browser ", ", navegador ", ", Browser ", ", browser "),
    " · pertes ": (" · loss ", " · pérdidas ", " · Verlust ", " · perdite "),
    " · son : ": (" · sound: ", " · sonido: ", " · Ton: ", " · audio: "),
    "aucune donnée": ("no data", "sin datos", "keine Daten", "nessun dato"),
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
  const skip = n => n.parentElement && n.parentElement.closest("textarea, script, style, [translate=no]");
  const walk = node => {
    if (node.nodeType === 3) {
      if (!skip(node)) { const t = T(node.data); if (t !== node.data) node.data = t; }
      return;
    }
    if (node.nodeType !== 1 || node.matches("script, style, [translate=no]")) return;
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
