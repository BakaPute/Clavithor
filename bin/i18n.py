"""Traductions. Le français est la langue du code ; chaque ligne donne l'anglais, l'espagnol, l'allemand, l'italien.

La langue « automatique » est celle de Steam (ce que l'on voit à l'écran en mode jeu), sinon celle du système.
"""
from __future__ import annotations

import json
import os
import re

LANGS = {"fr": "Français", "en": "English", "es": "Español", "de": "Deutsch", "it": "Italiano"}
_COLUMN = {"en": 0, "es": 1, "de": 2, "it": 3}
_STEAM = {"french": "fr", "english": "en", "spanish": "es", "latam": "es", "german": "de", "italian": "it"}

T = {
    # navigation
    "Infos": ("Stats", "Datos", "Status", "Stato"),
    "Jeu": ("Game", "Juego", "Spiel", "Gioco"),
    "Saisie": ("Input", "Entrada", "Eingabe", "Input"),
    "Accès": ("Quick", "Accesos", "Schnell", "Rapidi"),
    "Réglages": ("Settings", "Ajustes", "Optionen", "Opzioni"),
    "Pavé": ("Trackpad", "Panel", "Touchpad", "Touchpad"),
    "Clavier": ("Keyboard", "Teclado", "Tastatur", "Tastiera"),
    "Mixte": ("Split", "Mixto", "Geteilt", "Misto"),
    "Raccourcis": ("Shortcuts", "Atajos", "Kurzbefehle", "Scorciatoie"),
    "Profils": ("Profiles", "Perfiles", "Profile", "Profili"),
    "Ventilo": ("Fan", "Ventilador", "Lüfter", "Ventola"),
    "Batterie": ("Battery", "Batería", "Akku", "Batteria"),
    "Afficher": ("Show", "Mostrar", "Anzeigen", "Mostra"),
    "Quitter PS": ("Leave PS", "Salir de PS", "PS beenden", "Esci da PS"),
    # raccourcis
    "Menu Steam": ("Steam menu", "Menú Steam", "Steam-Menü", "Menu Steam"),
    "Menu rapide": ("Quick menu", "Menú rápido", "Schnellmenü", "Menu rapido"),
    "Capture": ("Screenshot", "Captura", "Aufnahme", "Cattura"),
    "Échap": ("Esc", "Esc", "Esc", "Esc"),
    "Plein écran": ("Fullscreen", "Pantalla completa", "Vollbild", "Schermo intero"),
    "Fermer": ("Close", "Cerrar", "Schließen", "Chiudi"),
    "Copier": ("Copy", "Copiar", "Kopieren", "Copia"),
    "Coller": ("Paste", "Pegar", "Einfügen", "Incolla"),
    "Tout choisir": ("Select all", "Seleccionar todo", "Alles wählen", "Seleziona tutto"),
    "Annuler": ("Undo", "Deshacer", "Rückgängig", "Annulla"),
    "Précédent": ("Previous", "Anterior", "Zurück", "Precedente"),
    "Lecture": ("Play", "Reproducir", "Wiedergabe", "Riproduci"),
    "Suivant": ("Next", "Siguiente", "Weiter", "Successivo"),
    "Entrée": ("Enter", "Intro", "Enter", "Invio"),
    "Effacer": ("Delete", "Borrar", "Löschen", "Canc"),
    "Maj": ("Shift", "Mayús", "Shift", "Maiusc"),
    "MAJ": ("CAPS", "BLOQ", "FEST", "BLOC"),
    "Espace": ("Space", "Espacio", "Leer", "Spazio"),
    "Clic gauche": ("Left click", "Clic izquierdo", "Linksklick", "Clic sinistro"),
    "Clic droit": ("Right click", "Clic derecho", "Rechtsklick", "Clic destro"),
    "Volume": ("Volume", "Volumen", "Lautstärke", "Volume"),
    "Luminosité haut": ("Top brightness", "Brillo arriba", "Helligkeit oben", "Luminosità sopra"),
    "Luminosité bas": ("Bottom brightness", "Brillo abajo", "Helligkeit unten", "Luminosità sotto"),
    "Muet": ("Mute", "Silencio", "Stumm", "Muto"),
    "Toucher encore « Fermer » pour confirmer": ("Tap “Close” again to confirm", "Toca «Cerrar» otra vez para confirmar", "Zum Bestätigen erneut „Schließen“ antippen", "Tocca di nuovo «Chiudi» per confermare"),
    "Touche encore « Fermer » pour confirmer": ("Tap “Close” again to confirm", "Toca «Cerrar» otra vez para confirmar", "Zum Bestätigen erneut „Schließen“ antippen", "Tocca di nuovo «Chiudi» per confermare"),
    "Toucher : clic  ·  Deux doigts : défiler  ·  Toucher puis glisser : déplacer": ("Tap: click  ·  Two fingers: scroll  ·  Tap then drag: move", "Tocar: clic  ·  Dos dedos: desplazar  ·  Tocar y arrastrar: mover", "Tippen: Klick  ·  Zwei Finger: scrollen  ·  Tippen und ziehen: verschieben", "Tocco: clic  ·  Due dita: scorri  ·  Tocca e trascina: sposta"),
    # réglages
    "Vitesse du pointeur": ("Pointer speed", "Velocidad del puntero", "Zeigertempo", "Velocità puntatore"),
    "Vitesse du défilement": ("Scroll speed", "Velocidad de desplazamiento", "Scrolltempo", "Velocità scorrimento"),
    "Glisser = doigt (Steam)": ("Drag = finger (Steam)", "Arrastrar = dedo (Steam)", "Ziehen = Finger (Steam)", "Trascina = dito (Steam)"),
    "Toucher = clic": ("Tap to click", "Tocar = clic", "Tippen = Klick", "Tocco = clic"),
    "Défilement naturel": ("Natural scrolling", "Desplazamiento natural", "Natürliches Scrollen", "Scorrimento naturale"),
    "Inertie du curseur": ("Cursor glide", "Inercia del cursor", "Zeiger-Nachlauf", "Inerzia del cursore"),
    "Vibrations": ("Vibration", "Vibración", "Vibration", "Vibrazione"),
    "Clic droit à 2 doigts": ("Two-finger right click", "Clic derecho con 2 dedos", "Rechtsklick mit 2 Fingern", "Clic destro a 2 dita"),
    "Clic droit par appui long": ("Long-press right click", "Clic derecho al mantener", "Rechtsklick durch Halten", "Clic destro tenendo premuto"),
    "Clic milieu à 3 doigts": ("Three-finger middle click", "Clic central con 3 dedos", "Mittelklick mit 3 Fingern", "Clic centrale a 3 dita"),
    "Balayages à 3 doigts": ("Three-finger swipes", "Deslizar con 3 dedos", "Wischen mit 3 Fingern", "Scorrimenti a 3 dita"),
    "Extinction auto": ("Auto screen off", "Apagado automático", "Automatisch aus", "Spegnimento auto"),
    "Extinction si masqué": ("Off when hidden", "Apagado si oculto", "Aus wenn versteckt", "Spento se nascosto"),
    "Extinction des infos": ("Stats screen off", "Apagado de datos", "Status aus nach", "Spegnimento stato"),
    "Suivre l'atténuation du haut": ("Follow top dimming", "Seguir atenuación superior", "Oben mitdimmen", "Segui attenuazione sopra"),
    "Répétition des touches": ("Key repeat", "Repetición de teclas", "Tastenwiederholung", "Ripetizione tasti"),
    "Mode stylet": ("Pen mode", "Modo lápiz", "Stiftmodus", "Modalità penna"),
    "Pavé PS avec Chiaki": ("PS pad with Chiaki", "Panel PS con Chiaki", "PS-Feld mit Chiaki", "Touchpad PS con Chiaki"),
    "Langue": ("Language", "Idioma", "Sprache", "Lingua"),
    "Jamais": ("Never", "Nunca", "Nie", "Mai"),
    "Oui": ("Yes", "Sí", "Ja", "Sì"),
    "Oui +": ("Yes +", "Sí +", "Ja +", "Sì +"),
    "Non": ("No", "No", "Nein", "No"),
    "Perso": ("Custom", "Propio", "Eigene", "Personale"),
    "Cyan": ("Cyan", "Cian", "Cyan", "Ciano"),
    "Violet": ("Purple", "Violeta", "Violett", "Viola"),
    "Vert": ("Green", "Verde", "Grün", "Verde"),
    "Ambre": ("Amber", "Ámbar", "Bernstein", "Ambra"),
    "Rose": ("Pink", "Rosa", "Rosa", "Rosa"),
    "Lente": ("Slow", "Lenta", "Langsam", "Lenta"),
    "Normale": ("Normal", "Normal", "Normal", "Normale"),
    "Rapide": ("Fast", "Rápida", "Schnell", "Veloce"),
    "Alertes": ("Alerts", "Alertas", "Warnungen", "Avvisi"),
    "Activé": ("On", "Activado", "An", "Attivo"),
    "Désactivé": ("Off", "Desactivado", "Aus", "Spento"),
    "Désactiver": ("Turn off", "Desactivar", "Ausschalten", "Disattiva"),
    "Réglage non enregistré": ("Setting not saved", "Ajuste no guardado", "Einstellung nicht gespeichert", "Impostazione non salvata"),
    "Clavier : redémarre la console pour l'appliquer": ("Keyboard: restart the console to apply", "Teclado: reinicia la consola para aplicarlo", "Tastatur: Konsole neu starten", "Tastiera: riavvia la console per applicare"),
    "Écriture refusée : {}": ("Write refused: {}", "Escritura rechazada: {}", "Schreiben verweigert: {}", "Scrittura rifiutata: {}"),
    "luminosité": ("brightness", "brillo", "Helligkeit", "luminosità"),
    "Luminosité bas non mémorisée : Armada va la remettre": ("Bottom brightness not saved: Armada will reset it", "Brillo inferior no guardado: Armada lo restablecerá", "Untere Helligkeit nicht gespeichert: Armada setzt sie zurück", "Luminosità sotto non salvata: Armada la ripristinerà"),
    # tableau de bord
    "PROCESSEUR": ("CPU", "PROCESADOR", "PROZESSOR", "PROCESSORE"),
    "GRAPHIQUE": ("GPU", "GRÁFICA", "GRAFIK", "GRAFICA"),
    "IMAGES PAR SECONDE": ("FRAMES PER SECOND", "FOTOGRAMAS POR SEGUNDO", "BILDER PRO SEKUNDE", "FOTOGRAMMI AL SECONDO"),
    "MÉMOIRE": ("MEMORY", "MEMORIA", "SPEICHER", "MEMORIA"),
    "BATTERIE": ("BATTERY", "BATERÍA", "AKKU", "BATTERIA"),
    "STOCKAGE": ("STORAGE", "ALMACENAMIENTO", "DATENTRÄGER", "ARCHIVIO"),
    "TEMPÉRATURES": ("TEMPERATURES", "TEMPERATURAS", "TEMPERATUREN", "TEMPERATURE"),
    "RÉSEAU": ("NETWORK", "RED", "NETZWERK", "RETE"),
    "processeur": ("CPU", "procesador", "Prozessor", "processore"),
    "graphique": ("GPU", "gráfica", "Grafik", "grafica"),
    "Fréquence": ("Frequency", "Frecuencia", "Takt", "Frequenza"),
    "Fréquence (max {} MHz)": ("Frequency (max {} MHz)", "Frecuencia (máx. {} MHz)", "Takt (max. {} MHz)", "Frequenza (max {} MHz)"),
    "Pendant un jeu, en mode jeu": ("During a game, in Game Mode", "Durante un juego, en modo juego", "Im Spiel, im Spielmodus", "Durante un gioco, in modalità gioco"),
    "{} ms par image": ("{} ms per frame", "{} ms por fotograma", "{} ms pro Bild", "{} ms per fotogramma"),
    "sur {} Go": ("of {} GB", "de {} GB", "von {} GB", "di {} GB"),
    "Go": ("GB", "GB", "GB", "GB"),
    "Go libres": ("GB free", "GB libres", "GB frei", "GB liberi"),
    "Pleine dans {}": ("Full in {}", "Llena en {}", "Voll in {}", "Carica tra {}"),
    "Encore {} environ": ("About {} left", "Quedan unas {}", "Noch etwa {}", "Circa {} rimaste"),
    "En charge": ("Charging", "Cargando", "Lädt", "In carica"),
    "Chargée": ("Charged", "Cargada", "Geladen", "Carica"),
    "Sur batterie": ("On battery", "Con batería", "Im Akkubetrieb", "A batteria"),
    "Hors ligne": ("Offline", "Sin conexión", "Offline", "Non in rete"),
    "Allumée depuis {} h {}": ("Up for {} h {}", "Encendida desde hace {} h {}", "Läuft seit {} h {}", "Accesa da {} h {}"),
    "Ventilateur {} tr/min": ("Fan {} rpm", "Ventilador {} rpm", "Lüfter {} U/min", "Ventola {} giri/min"),
    "IPKVM : quelqu'un regarde": ("IPKVM: someone is watching", "IPKVM: alguien está mirando", "IPKVM: jemand schaut zu", "IPKVM: qualcuno guarda"),
    "IPKVM activé": ("IPKVM on", "IPKVM activado", "IPKVM an", "IPKVM attivo"),
    "IPKVM éteint": ("IPKVM off", "IPKVM apagado", "IPKVM aus", "IPKVM spento"),
    # IPKVM
    "Démarrage…": ("Starting…", "Iniciando…", "Startet…", "Avvio…"),
    "Quelqu'un est connecté": ("Someone is connected", "Alguien está conectado", "Jemand ist verbunden", "Qualcuno è connesso"),
    "En attente de connexion": ("Waiting for a connection", "Esperando conexión", "Warte auf Verbindung", "In attesa di connessione"),
    "Contrôle à distance": ("Remote control", "Control remoto", "Fernsteuerung", "Controllo remoto"),
    "Les deux écrans dans le navigateur de ton PC": ("Both screens in your PC's browser", "Las dos pantallas en el navegador de tu PC", "Beide Bildschirme im Browser deines PCs", "I due schermi nel browser del PC"),
    "Clavier, souris, texte et fichiers": ("Keyboard, mouse, text and files", "Teclado, ratón, texto y archivos", "Tastatur, Maus, Text und Dateien", "Tastiera, mouse, testo e file"),
    "Même réseau Wi-Fi uniquement, protégé par un code": ("Same Wi-Fi network only, protected by a code", "Solo la misma red Wi-Fi, protegido por un código", "Nur im selben WLAN, mit Code geschützt", "Solo stessa rete Wi-Fi, protetto da un codice"),
    "1.  Sur ton PC, ouvre cette adresse": ("1.  On your PC, open this address", "1.  En tu PC, abre esta dirección", "1.  Öffne am PC diese Adresse", "1.  Sul PC, apri questo indirizzo"),
    "2.  Tape ce code": ("2.  Type this code", "2.  Escribe este código", "2.  Gib diesen Code ein", "2.  Digita questo codice"),
    "Le navigateur signale un certificat inconnu : c'est normal, continue.": ("The browser warns about an unknown certificate: that's expected.", "El navegador avisa de un certificado desconocido: es normal.", "Der Browser meldet ein unbekanntes Zertifikat: das ist normal.", "Il browser segnala un certificato sconosciuto: è normale."),
    "Activer le contrôle à distance": ("Start remote control", "Activar control remoto", "Fernsteuerung starten", "Attiva controllo remoto"),
    "Redémarrage du contrôle à distance…": ("Restarting remote control…", "Reiniciando el control remoto…", "Fernsteuerung startet neu…", "Riavvio del controllo remoto…"),
    "Téléchargement du module vidéo…": ("Downloading the video module…", "Descargando el módulo de vídeo…", "Videomodul wird geladen…", "Scarico il modulo video…"),
    "Téléchargement du module de capture… Cela peut prendre quelques minutes, une seule fois.": ("Downloading the capture module… This can take a few minutes, only once.", "Descargando el módulo de captura… Puede tardar unos minutos, solo una vez.", "Aufnahmemodul wird geladen… Das kann einmalig einige Minuten dauern.", "Scarico il modulo di cattura… Può richiedere qualche minuto, una sola volta."),
    "Arrêt : trop de codes faux": ("Stopped: too many wrong codes", "Parado: demasiados códigos erróneos", "Gestoppt: zu viele falsche Codes", "Fermato: troppi codici errati"),
    "Arrêt automatique : personne depuis 5 min": ("Auto stop: nobody for 5 min", "Parada automática: nadie desde hace 5 min", "Automatisch gestoppt: 5 Min. niemand", "Arresto automatico: nessuno da 5 min"),
    "Arrêté depuis la page web": ("Stopped from the web page", "Parado desde la página web", "Von der Webseite gestoppt", "Fermato dalla pagina web"),
    "Le serveur s'est arrêté": ("The server stopped", "El servidor se ha detenido", "Der Server wurde beendet", "Il server si è fermato"),
    # profils et ventilateur
    "Éco": ("Eco", "Eco", "Eco", "Eco"),
    "Équilibré": ("Balanced", "Equilibrado", "Ausgewogen", "Bilanciato"),
    "MODE D'ARMADA": ("ARMADA MODE", "MODO DE ARMADA", "ARMADA-MODUS", "MODALITÀ ARMADA"),
    "MES PROFILS": ("MY PROFILES", "MIS PERFILES", "MEINE PROFILE", "I MIEI PROFILI"),
    "+ Nouveau": ("+ New", "+ Nuevo", "+ Neu", "+ Nuovo"),
    "+ Nouvelle": ("+ New", "+ Nueva", "+ Neu", "+ Nuova"),
    "Perso {}": ("Custom {}", "Propio {}", "Eigenes {}", "Mio {}"),
    "Courbe {}": ("Curve {}", "Curva {}", "Kurve {}", "Curva {}"),
    "Processeur bridé": ("CPU limit", "Límite de CPU", "CPU-Drossel", "Limite CPU"),
    "Puce graphique": ("GPU ceiling", "Techo de GPU", "GPU-Maximum", "Tetto GPU"),
    "Ventilateur": ("Fan", "Ventilador", "Lüfter", "Ventola"),
    "Libre": ("None", "Libre", "Keine", "Nessuno"),
    "Un peu": ("Light", "Poco", "Leicht", "Poco"),
    "Moyen": ("Medium", "Medio", "Mittel", "Medio"),
    "Fort": ("Strong", "Fuerte", "Stark", "Forte"),
    "Du mode": ("From mode", "Del modo", "Vom Modus", "Della modalità"),
    "Selon le mode": ("From mode", "Según el modo", "Je nach Modus", "Secondo modalità"),
    "Supprimer ce profil": ("Delete profile", "Borrar perfil", "Profil löschen", "Elimina profilo"),
    "Supprimer la courbe": ("Delete curve", "Borrar curva", "Kurve löschen", "Elimina curva"),
    "Un profil perso règle le processeur, la puce graphique et le ventilateur.": ("A custom profile sets the CPU, the GPU and the fan.", "Un perfil propio ajusta CPU, GPU y ventilador.", "Ein eigenes Profil regelt CPU, GPU und Lüfter.", "Un profilo personale regola CPU, GPU e ventola."),
    "Touche « + Nouveau » pour en créer un.": ("Tap “+ New” to create one.", "Toca «+ Nuevo» para crear uno.", "Tippe auf „+ Neu“, um eines anzulegen.", "Tocca «+ Nuovo» per crearne uno."),
    "Le service d'énergie d'Armada ne répond pas": ("Armada's power service is not responding", "El servicio de energía de Armada no responde", "Armadas Energiedienst antwortet nicht", "Il servizio energia di Armada non risponde"),
    "{} °C · ventilateur {} %": ("{} °C · fan {} %", "{} °C · ventilador {} %", "{} °C · Lüfter {} %", "{} °C · ventola {} %"),
    "Maintenant : {} % à {} °C": ("Now: {} % at {} °C", "Ahora: {} % a {} °C", "Jetzt: {} % bei {} °C", "Ora: {} % a {} °C"),
    "Choisis une courbe, ou crées-en une, pour la dessiner.": ("Pick a curve, or create one, to draw it.", "Elige o crea una curva para dibujarla.", "Wähle oder erstelle eine Kurve, um sie zu zeichnen.", "Scegli o crea una curva per disegnarla."),
    "Le profil Perso {} impose sa propre courbe.": ("Custom profile {} uses its own curve.", "El perfil Propio {} usa su propia curva.", "Eigenes Profil {} nutzt seine eigene Kurve.", "Il profilo Mio {} usa la sua curva."),
    "Refusé : {}": ("Refused: {}", "Rechazado: {}", "Abgelehnt: {}", "Rifiutato: {}"),
    "Le module Decky ne répond pas : redémarre la console": ("The Decky plugin is not responding: restart the console", "El módulo Decky no responde: reinicia la consola", "Das Decky-Plugin antwortet nicht: Konsole neu starten", "Il plugin Decky non risponde: riavvia la console"),
    "Demande envoyée…": ("Request sent…", "Solicitud enviada…", "Anfrage gesendet…", "Richiesta inviata…"),
    "Armada n'a pas accepté le profil": ("Armada refused the profile", "Armada no ha aceptado el perfil", "Armada hat das Profil abgelehnt", "Armada ha rifiutato il profilo"),
    # bilan et alertes
    "DERNIÈRE PARTIE": ("LAST SESSION", "ÚLTIMA PARTIDA", "LETZTE SITZUNG", "ULTIMA PARTITA"),
    "Le bilan s'affiche après une partie d'au moins une minute.": ("A summary appears after a session of at least one minute.", "El resumen aparece tras una partida de al menos un minuto.", "Nach mindestens einer Minute Spiel erscheint die Bilanz.", "Il riepilogo appare dopo almeno un minuto di gioco."),
    "FPS moyen": ("Average FPS", "FPS medios", "Ø FPS", "FPS medi"),
    "FPS bas": ("Low FPS", "FPS mínimos", "Niedrige FPS", "FPS minimi"),
    "Processeur max": ("Max CPU", "CPU máx.", "CPU max.", "CPU max"),
    "Puce max": ("Max GPU", "GPU máx.", "GPU max.", "GPU max"),
    "Puissance": ("Power", "Potencia", "Leistung", "Potenza"),
    "Jeu hors Steam": ("Non-Steam game", "Juego fuera de Steam", "Steam-fremdes Spiel", "Gioco non Steam"),
    "Batterie faible : {} %": ("Low battery: {} %", "Batería baja: {} %", "Akku schwach: {} %", "Batteria scarica: {} %"),
    "La console chauffe : {} °C": ("The console is hot: {} °C", "La consola se calienta: {} °C", "Die Konsole wird heiß: {} °C", "La console scalda: {} °C"),
    # réglages par catégories et lumières
    "Pointeur": ("Pointer", "Puntero", "Zeiger", "Puntatore"),
    "Écran": ("Screen", "Pantalla", "Bildschirm", "Schermo"),
    "Apparence": ("Appearance", "Apariencia", "Aussehen", "Aspetto"),
    "Lumières": ("Lights", "Luces", "Licht", "Luci"),
    'La dernière utilisée': ('Last one used', 'La última usada', 'Zuletzt benutzte', "L'ultima usata"),
    "Fixe": ("Steady", "Fijo", "Statisch", "Fisso"),
    "Respiration": ("Breathing", "Respiración", "Atmen", "Respiro"),
    "Rotation": ("Spinning", "Rotación", "Drehen", "Rotazione"),
    "Arc-en-ciel": ("Rainbow", "Arcoíris", "Regenbogen", "Arcobaleno"),
    "Selon la température": ("By temperature", "Según la temperatura", "Nach Temperatur", "In base alla temperatura"),
    "Selon la batterie": ("By battery", "Según la batería", "Nach Akku", "In base alla batteria"),
    "Bleu": ("Blue", "Azul", "Blau", "Blu"),
    "Rouge": ("Red", "Rojo", "Rot", "Rosso"),
    "Orange": ("Orange", "Naranja", "Orange", "Arancione"),
    "Jaune": ("Yellow", "Amarillo", "Gelb", "Giallo"),
    "Blanc": ("White", "Blanco", "Weiß", "Bianco"),
    "Noir": ("Black", "Negro", "Schwarz", "Nero"),
    "Nuit": ("Night", "Noche", "Nacht", "Notte"),
    "Graphite": ("Graphite", "Grafito", "Graphit", "Grafite"),
    "Prune": ("Plum", "Ciruela", "Pflaume", "Prugna"),
    "Forêt": ("Forest", "Bosque", "Wald", "Foresta"),
    "Brique": ("Brick", "Ladrillo", "Ziegel", "Mattone"),
    "Contour": ("Outline", "Contorno", "Umriss", "Contorno"),
    "Carrés": ("Square", "Cuadradas", "Eckig", "Squadrati"),
    "Normaux": ("Normal", "Normales", "Normal", "Normali"),
    "Très ronds": ("Very round", "Muy redondas", "Sehr rund", "Molto tondi"),
    "Après un changement de clavier, redémarre la console.": ("After changing the keyboard, restart the console.", "Tras cambiar de teclado, reinicia la consola.", "Nach einem Tastaturwechsel die Konsole neu starten.", "Dopo aver cambiato tastiera, riavvia la console."),
    "Page au premier toucher": ("Page on first touch", "Página al primer toque", "Seite beim ersten Antippen", "Pagina al primo tocco"),
    "Couleur principale": ("Accent colour", "Color principal", "Akzentfarbe", "Colore principale"),
    "Couleur des menus": ("Menu colour", "Color de los menús", "Menüfarbe", "Colore dei menu"),
    "Coins": ("Corners", "Esquinas", "Ecken", "Angoli"),
    "Raccourcis au-dessus du pavé tactile": ("Shortcuts above the trackpad", "Atajos sobre el panel táctil", "Kurzbefehle über dem Touchpad", "Scorciatoie sopra il touchpad"),
    "Bouton {}": ("Button {}", "Botón {}", "Taste {}", "Pulsante {}"),
    "Les lumières des sticks sont introuvables sur cette console.": ("Stick lights not found on this console.", "No se encuentran las luces de los sticks.", "Stick-Lichter auf dieser Konsole nicht gefunden.", "Luci degli stick non trovate su questa console."),
    "Lumières gérées par": ("Lights managed by", "Luces gestionadas por", "Licht gesteuert von", "Luci gestite da"),
    "La couleur reste celle réglée dans Armada Control.": ("The colour stays as set in Armada Control.", "El color sigue siendo el de Armada Control.", "Die Farbe bleibt wie in Armada Control.", "Il colore resta quello di Armada Control."),
    "Effet": ("Effect", "Efecto", "Effekt", "Effetto"),
    "Stick gauche": ("Left stick", "Stick izquierdo", "Linker Stick", "Stick sinistro"),
    "Stick droit": ("Right stick", "Stick derecho", "Rechter Stick", "Stick destro"),
    "Luminosité": ("Brightness", "Brillo", "Helligkeit", "Luminosità"),
    "Vitesse": ("Speed", "Velocidad", "Tempo", "Velocità"),
    "Inverser le sens": ("Reverse direction", "Invertir el sentido", "Richtung umkehren", "Inverti il senso"),
    "Paliers · maintenant {} °C": ("Thresholds · now {} °C", "Umbrales · ahora {} °C", "Schwellen · jetzt {} °C", "Soglie · ora {} °C"),
    "Paliers · maintenant {} %": ("Thresholds · now {} %", "Umbrales · ahora {} %", "Schwellen · jetzt {} %", "Soglie · ora {} %"),
    "Bleu jusqu'à": ("Blue up to", "Azul hasta", "Blau bis", "Blu fino a"),
    "Rouge à partir de": ("Red from", "Rojo a partir de", "Rot ab", "Rosso da"),
    "Rouge jusqu'à": ("Red up to", "Rojo hasta", "Rot bis", "Rosso fino a"),
    "Vert au-dessus de": ("Green above", "Verde por encima de", "Grün über", "Verde oltre"),
    "Dégradé entre les paliers": ("Gradient between thresholds", "Degradado entre umbrales", "Verlauf zwischen den Schwellen", "Sfumatura tra le soglie"),
    "Entre les deux : vert, ou un dégradé du bleu au rouge.": ("In between: green, or a blue to red gradient.", "Entre ambos: verde, o un degradado de azul a rojo.", "Dazwischen: grün oder ein Verlauf von Blau nach Rot.", "In mezzo: verde, o una sfumatura dal blu al rosso."),
    "Entre les deux : orange. En charge, la lumière respire.": ("In between: orange. While charging, the light breathes.", "Entre ambos: naranja. Al cargar, la luz respira.", "Dazwischen: orange. Beim Laden pulsiert das Licht.", "In mezzo: arancione. In carica la luce respira."),
    "Les deux": ("Both", "Ambos", "Beide", "Entrambi"),
    "Les sticks diffèrent : un changement ici s'applique aux deux.": ("The sticks differ: a change here applies to both.", "Los sticks son distintos: un cambio aquí se aplica a los dos.", "Die Sticks unterscheiden sich: Änderungen hier gelten für beide.", "Gli stick sono diversi: una modifica qui vale per entrambi."),
    "Couleur": ("Colour", "Color", "Farbe", "Colore"),
    "Réactivée au prochain lancement : en pleine partie, le jeu se figerait.": ("Back on at the next start: mid-game, the game would freeze.", "Se reactivará al volver a iniciar: en plena partida el juego se bloquearía.", "Wieder aktiv beim nächsten Start: mitten im Spiel würde es einfrieren.", "Si riattiva al prossimo avvio: a partita in corso il gioco si bloccherebbe."),
    "Zone par zone": ("Zone by zone", "Zona por zona", "Zone für Zone", "Zona per zona"),
    "Deux couleurs": ("Two colours", "Dos colores", "Zwei Farben", "Due colori"),
    "Dégradé": ("Gradient", "Degradado", "Verlauf", "Sfumatura"),
    "Fondu": ("Crossfade", "Fundido", "Überblenden", "Dissolvenza"),
    "Cycle de couleurs": ("Colour cycle", "Ciclo de colores", "Farbwechsel", "Ciclo di colori"),
    "Battement de cœur": ("Heartbeat", "Latido", "Herzschlag", "Battito"),
    "Clignotant": ("Blinking", "Intermitente", "Blinken", "Lampeggio"),
    "Étincelles": ("Sparkles", "Chispas", "Funken", "Scintille"),
    "Flamme": ("Flame", "Llama", "Flamme", "Fiamma"),
    "Jauge de batterie": ("Battery gauge", "Indicador de batería", "Akkuanzeige", "Indicatore batteria"),
    "Les deux sticks clignotent en alternance. Le noir éteint.": ("The two sticks blink in turn. Black means off.", "Los dos sticks parpadean por turnos. El negro apaga.", "Beide Sticks blinken abwechselnd. Schwarz ist aus.", "I due stick lampeggiano alternati. Il nero spegne."),
    "La première couleur en fond, des éclats de la deuxième.": ("First colour in the background, flashes of the second.", "El primer color de fondo, destellos del segundo.", "Erste Farbe als Grund, Blitze der zweiten.", "Il primo colore di sfondo, lampi del secondo."),
    "Pour une vraie flamme : rouge et orange.": ("For a real flame: red and orange.", "Para una llama real: rojo y naranja.", "Für eine echte Flamme: Rot und Orange.", "Per una vera fiamma: rosso e arancione."),
    "Les zones s'allument selon la charge restante.": ("Zones light up with the remaining charge.", "Las zonas se encienden según la carga restante.", "Die Zonen leuchten je nach Restladung.", "Le zone si accendono secondo la carica residua."),
    "Zone {}": ("Zone {}", "Zona {}", "Zone {}", "Zona {}"),
    "Couleur de la zone": ("Zone colour", "Color de la zona", "Farbe der Zone", "Colore della zona"),
    "Deuxième couleur": ("Second colour", "Segundo color", "Zweite Farbe", "Secondo colore"),
    "Faire tourner": ("Rotate", "Hacer girar", "Drehen lassen", "Fai ruotare"),
    "VENTILATEUR": ("FAN", "VENTILADOR", "LÜFTER", "VENTOLA"),
    # LSFG
    "JEUX": ("GAMES", "JUEGOS", "SPIELE", "GIOCHI"),
    "Liste des jeux (LSFG)": ("Game list (LSFG)", "Lista de juegos (LSFG)", "Spieleliste (LSFG)", "Elenco giochi (LSFG)"),
    "Liste": ("List", "Lista", "Liste", "Elenco"),
    "Carrousel": ("Carousel", "Carrusel", "Karussell", "Carosello"),
    "Grille, 2 lignes": ("Grid, 2 rows", "Cuadrícula, 2 filas", "Raster, 2 Reihen", "Griglia, 2 righe"),
    "Grille, 3 lignes": ("Grid, 3 rows", "Cuadrícula, 3 filas", "Raster, 3 Reihen", "Griglia, 3 righe"),
    "Qualité du flux": ("Flow scale", "Calidad del flujo", "Flussqualität", "Qualità del flusso"),
    "Mode léger": ("Performance mode", "Modo ligero", "Leichtmodus", "Modalità leggera"),
    "Supprimer le profil": ("Delete profile", "Borrar perfil", "Profil löschen", "Elimina profilo"),
    "Aucun jeu installé trouvé.": ("No installed game found.", "No se han encontrado juegos.", "Keine installierten Spiele.", "Nessun gioco installato."),
    "Les réglages seront pris au prochain lancement du jeu.": ("Settings apply the next time the game starts.", "Los ajustes se aplican al próximo inicio del juego.", "Gilt ab dem nächsten Spielstart.", "Valgono dal prossimo avvio del gioco."),
    "Réglage LSFG non enregistré": ("LSFG setting not saved", "Ajuste LSFG no guardado", "LSFG-Einstellung nicht gespeichert", "Impostazione LSFG non salvata"),
    "Profil LSFG non créé": ("LSFG profile not created", "Perfil LSFG no creado", "LSFG-Profil nicht angelegt", "Profilo LSFG non creato"),
    "Installer le moteur": ("Install the engine", "Instalar el motor", "Engine installieren", "Installa il motore"),
    "Activer pour ce jeu": ("Enable for this game", "Activar en este juego", "Für dieses Spiel aktivieren", "Attiva per questo gioco"),
    "Désactiver ce jeu": ("Disable this game", "Desactivar este juego", "Für dieses Spiel aus", "Disattiva questo gioco"),
    "Retirer le moteur": ("Remove the engine", "Quitar el motor", "Engine entfernen", "Rimuovi il motore"),
    "Touche encore pour retirer le moteur": ("Tap again to remove the engine", "Toca otra vez para quitar el motor", "Nochmal tippen, um die Engine zu entfernen", "Tocca ancora per rimuovere il motore"),
    "Moteur chargé dans le jeu : les changements s'appliquent en direct.": ("Engine loaded in the game: changes apply live.", "Motor cargado en el juego: los cambios se aplican al momento.", "Engine im Spiel geladen: Änderungen gelten sofort.", "Motore caricato nel gioco: le modifiche sono immediate."),
    "Réglages transmis, mais le jeu n'a pas chargé le moteur.": ("Settings sent, but the game did not load the engine.", "Ajustes enviados, pero el juego no cargó el motor.", "Einstellungen übergeben, aber das Spiel hat die Engine nicht geladen.", "Impostazioni inviate, ma il gioco non ha caricato il motore."),
    "Modèle et mode léger : pris au prochain lancement du jeu.": ("Model and light mode: applied next time the game starts.", "Modelo y modo ligero: se aplican al volver a iniciar el juego.", "Modell und Leichtmodus: gelten beim nächsten Spielstart.", "Modello e modalità leggera: al prossimo avvio del gioco."),
    "LSFG 4 : pas de mode léger": ("LSFG 4: no light mode", "LSFG 4: sin modo ligero", "LSFG 4: kein Leichtmodus", "LSFG 4: senza modalità leggera"),
    "Parti sans OmniThor : redémarre la console. Si ça continue, vide ses options de lancement.": ("Started without OmniThor: restart the console. If it happens again, clear its launch options.", "Iniciado sin OmniThor: reinicia la consola. Si se repite, vacía sus opciones de lanzamiento.", "Ohne OmniThor gestartet: Konsole neu starten. Falls es bleibt, Startoptionen leeren.", "Avviato senza OmniThor: riavvia la console. Se succede ancora, svuota le opzioni di avvio."),
    "Ferme puis relance le jeu pour activer le moteur.": ("Close and restart the game to start the engine.", "Cierra y reinicia el juego para activar el motor.", "Spiel schließen und neu starten, um die Engine zu aktivieren.", "Chiudi e riavvia il gioco per attivare il motore."),
    "Au dernier lancement, le jeu a bien reçu ces réglages.": ("At the last launch the game received these settings.", "En el último inicio el juego recibió estos ajustes.", "Beim letzten Start hat das Spiel diese Einstellungen erhalten.", "All'ultimo avvio il gioco ha ricevuto queste impostazioni."),
    "La génération d'images ajoute des images entre celles du jeu.": ("Frame generation adds frames between those of the game.", "La generación de fotogramas añade imágenes entre las del juego.", "Bildgenerierung fügt Bilder zwischen die des Spiels ein.", "La generazione di fotogrammi aggiunge immagini tra quelle del gioco."),
    "Il faut posséder Lossless Scaling sur Steam.": ("You need to own Lossless Scaling on Steam.", "Necesitas tener Lossless Scaling en Steam.", "Du brauchst Lossless Scaling auf Steam.", "Serve Lossless Scaling su Steam."),
    "OmniThor télécharge le moteur lsfg-vk 2.1 (0,4 Mo).": ("OmniThor downloads the lsfg-vk 2.1 engine (0.4 MB).", "OmniThor descarga el motor lsfg-vk 2.1 (0,4 MB).", "OmniThor lädt die Engine lsfg-vk 2.1 herunter (0,4 MB).", "OmniThor scarica il motore lsfg-vk 2.1 (0,4 MB)."),
    "Téléchargement…": ("Downloading…", "Descargando…", "Wird geladen…", "Download…"),
    "Moteur pas encore installé": ("Engine not installed yet", "Motor aún sin instalar", "Engine noch nicht installiert", "Motore non ancora installato"),
    "Il manque un fichier de Lossless Scaling.": ("A Lossless Scaling file is missing.", "Falta un archivo de Lossless Scaling.", "Eine Datei von Lossless Scaling fehlt.", "Manca un file di Lossless Scaling."),
    "Installe Lossless Scaling depuis Steam, puis choisis sa version « lsfg-vk » :": ("Install Lossless Scaling from Steam, then pick its “lsfg-vk” version:", "Instala Lossless Scaling desde Steam y elige su versión «lsfg-vk»:", "Lossless Scaling in Steam installieren, dann die Version „lsfg-vk“ wählen:", "Installa Lossless Scaling da Steam, poi scegli la versione «lsfg-vk»:"),
    "Propriétés → Versions du jeu et bêtas → lsfg-vk.": ("Properties → Game Versions & Betas → lsfg-vk.", "Propiedades → Versiones del juego y betas → lsfg-vk.", "Eigenschaften → Spielversionen & Betas → lsfg-vk.", "Proprietà → Versioni del gioco e beta → lsfg-vk."),
    "Dans Steam, ouvre les propriétés de Lossless Scaling :": ("In Steam, open the properties of Lossless Scaling:", "En Steam, abre las propiedades de Lossless Scaling:", "Öffne in Steam die Eigenschaften von Lossless Scaling:", "In Steam, apri le proprietà di Lossless Scaling:"),
    "Versions du jeu et bêtas → lsfg-vk, puis laisse Steam télécharger.": ("Game Versions & Betas → lsfg-vk, then let Steam download.", "Versiones del juego y betas → lsfg-vk y deja que Steam descargue.", "Spielversionen & Betas → lsfg-vk, dann Steam laden lassen.", "Versioni del gioco e beta → lsfg-vk, poi lascia scaricare Steam."),
    "Journal : {}": ("Log: {}", "Registro: {}", "Protokoll: {}", "Registro: {}"),
    "Pas de génération d'images pour ce jeu.": ("No frame generation for this game.", "Sin generación de fotogramas en este juego.", "Keine Bildgenerierung für dieses Spiel.", "Nessuna generazione di fotogrammi per questo gioco."),
    "Téléchargement impossible : vérifie la connexion.": ("Download failed: check the connection.", "No se pudo descargar: revisa la conexión.", "Download fehlgeschlagen: Verbindung prüfen.", "Download non riuscito: controlla la connessione."),
    "Le fichier téléchargé n'est pas celui attendu : rien n'a été installé.": ("The downloaded file is not the expected one: nothing was installed.", "El archivo descargado no es el esperado: no se instaló nada.", "Die geladene Datei ist nicht die erwartete: nichts wurde installiert.", "Il file scaricato non è quello atteso: nulla è stato installato."),
    "Le moteur a refusé la configuration.": ("The engine rejected the configuration.", "El motor rechazó la configuración.", "Die Engine hat die Konfiguration abgelehnt.", "Il motore ha rifiutato la configurazione."),
    "Installation du moteur impossible.": ("Could not install the engine.", "No se pudo instalar el motor.", "Engine konnte nicht installiert werden.", "Impossibile installare il motore."),
    "Attention : sous la vitesse conseillée": ("Warning: below the recommended speed", "Atención: por debajo de la velocidad recomendada", "Achtung: unter der empfohlenen Drehzahl", "Attenzione: sotto la velocità consigliata"),
    "Fais glisser les points, sans limite.": ("Drag the points, no limits.", "Arrastra los puntos, sin límites.", "Punkte ziehen, ohne Grenzen.", "Trascina i punti, senza limiti."),
    "Alerte : sous le conseil à {} °C. La console peut surchauffer.": ("Warning: below the advice at {} °C. The console may overheat.", "Alerta: por debajo de lo recomendado a {} °C. La consola puede sobrecalentarse.", "Warnung: unter der Empfehlung bei {} °C. Die Konsole kann überhitzen.", "Avviso: sotto il consiglio a {} °C. La console può surriscaldarsi."),
    "LIMITE DE CHARGE · GLEIPNIR": ("CHARGE LIMIT · GLEIPNIR", "LÍMITE DE CARGA · GLEIPNIR", "LADEGRENZE · GLEIPNIR", "LIMITE DI CARICA · GLEIPNIR"),
    "Installer la limite": ("Install the limit", "Instalar el límite", "Grenze installieren", "Installa il limite"),
    "Arrêter la charge à": ("Stop charging at", "Detener la carga al", "Laden stoppen bei", "Ferma la carica al"),
    "Recharger pendant la veille": ("Charge while asleep", "Cargar en reposo", "Im Standby laden", "Ricarica in sospensione"),
    "Pas de limite": ("No limit", "Sin límite", "Keine Grenze", "Nessun limite"),
    "Active : aucune limite (100 %)": ("Active: no limit (100 %)", "Activo: sin límite (100 %)", "Aktiv: keine Grenze (100 %)", "Attivo: nessun limite (100 %)"),
    "Active : la charge s'arrête à {} %": ("Active: charging stops at {} %", "Activo: la carga se detiene al {} %", "Aktiv: Laden stoppt bei {} %", "Attivo: la carica si ferma al {} %"),
    "Elle reprend à {} %.": ("It resumes at {} %.", "Se reanuda al {} %.", "Bei {} % wird wieder geladen.", "Riprende al {} %."),
    "La batterie est au-dessus : elle ne se rechargera pas avant d'être redescendue.": ("The battery is above: it will not charge until it has come down.", "La batería está por encima: no cargará hasta que baje.", "Der Akku liegt darüber: er lädt erst, wenn er gesunken ist.", "La batteria è sopra: non si ricaricherà finché non scende."),
    "Profil LSFG non supprimé": ("LSFG profile not deleted", "Perfil LSFG no borrado", "LSFG-Profil nicht gelöscht", "Profilo LSFG non eliminato"),
    # limite de charge
    "Lancer le test (5 min)": ("Run the test (5 min)", "Lanzar la prueba (5 min)", "Test starten (5 Min.)", "Avvia il test (5 min)"),
    "Activer la limite": ("Turn the limit on", "Activar el límite", "Grenze einschalten", "Attiva il limite"),
    "Désactiver la limite": ("Turn the limit off", "Desactivar el límite", "Grenze ausschalten", "Disattiva il limite"),
    "Pas installée": ("Not installed", "No instalado", "Nicht installiert", "Non installato"),
    "Désactivée": ("Off", "Desactivado", "Ausgeschaltet", "Disattivato"),
    "Test en cours…": ("Test running…", "Prueba en curso…", "Test läuft…", "Test in corso…"),
    "À vérifier sur ta console": ("To be verified on your console", "Por verificar en tu consola", "Auf deiner Konsole zu prüfen", "Da verificare sulla tua console"),
    "La batterie s'use moins si elle ne reste pas à 100 %.": ("A battery ages slower when it is not kept at 100 %.", "La batería se desgasta menos si no está siempre al 100 %.", "Der Akku altert langsamer, wenn er nicht auf 100 % steht.", "La batteria si usura meno se non resta al 100 %."),
    "Rien ne change avant un test réussi sur ta console.": ("Nothing changes until a test passes on your console.", "Nada cambia hasta que una prueba tenga éxito.", "Nichts ändert sich, bevor ein Test besteht.", "Nulla cambia finché un test non riesce."),
    "La console charge normalement, jusqu'à 100 %.": ("The console charges normally, up to 100 %.", "La consola carga con normalidad, hasta el 100 %.", "Die Konsole lädt normal bis 100 %.", "La console si carica normalmente, fino al 100 %."),
    "Garde le chargeur branché, ne touche à rien pendant 5 minutes.": ("Keep the charger plugged in and wait 5 minutes.", "Deja el cargador conectado y espera 5 minutos.", "Ladegerät angeschlossen lassen, 5 Minuten warten.", "Lascia il caricatore collegato e attendi 5 minuti."),
    "Branche le chargeur, batterie entre 10 et 90 %, puis lance le test.": ("Plug in the charger, battery between 10 and 90 %, then run the test.", "Conecta el cargador, batería entre 10 y 90 %, y lanza la prueba.", "Ladegerät anschließen, Akku 10–90 %, dann Test starten.", "Collega il caricatore, batteria tra 10 e 90 %, poi avvia il test."),
    "Tant qu'il n'a pas réussi, la charge n'est pas limitée.": ("Until it passes, charging is not limited.", "Mientras no tenga éxito, la carga no se limita.", "Bis dahin wird das Laden nicht begrenzt.", "Finché non riesce, la carica non è limitata."),
    "Après une mise à jour d'Armada, le test est à refaire.": ("After an Armada update, run the test again.", "Tras actualizar Armada, repite la prueba.", "Nach einem Armada-Update Test wiederholen.", "Dopo un aggiornamento di Armada, ripeti il test."),
    "Dernier test : échec, la limite ne marche pas sur ce noyau.": ("Last test failed: the limit does not work on this kernel.", "Última prueba fallida: el límite no funciona con este núcleo.", "Letzter Test fehlgeschlagen: geht mit diesem Kernel nicht.", "Ultimo test fallito: il limite non funziona con questo kernel."),
    "Dernier test interrompu (chargeur débranché ?).": ("Last test interrupted (charger unplugged?).", "Última prueba interrumpida (¿cargador desconectado?).", "Letzter Test abgebrochen (Ladegerät getrennt?).", "Ultimo test interrotto (caricatore scollegato?)."),
    "Test refusé : vérifie que ça charge, entre 10 et 90 %.": ("Test refused: make sure it is charging, between 10 and 90 %.", "Prueba rechazada: comprueba que carga, entre 10 y 90 %.", "Test abgelehnt: muss laden, zwischen 10 und 90 %.", "Test rifiutato: deve essere in carica, tra 10 e 90 %."),
}


def tr(text: str, lang: str | None = None) -> str:
    column = _COLUMN.get(lang or current)
    found = T.get(text) if column is not None else None
    return found[column] if found else text


def tf(template: str, *values) -> str:
    """Une phrase à trous."""
    return tr(template).format(*values)


def steam_language(home: str) -> str | None:
    try:
        with open(os.path.join(home, ".steam/registry.vdf"), encoding="utf-8", errors="replace") as f:
            found = re.search(r'"language"\s+"([a-z]+)"', f.read())
    except OSError:
        return None
    return _STEAM.get(found.group(1), "en") if found else None


def system_language(home: str | None = None, env: dict | None = None, locale_conf: str = "/etc/locale.conf") -> str:
    home = home or os.path.expanduser("~")
    steam = steam_language(home)
    if steam:
        return steam
    env = os.environ if env is None else env
    value = env.get("LC_ALL") or env.get("LANG") or ""
    if not value or value.startswith(("C", "POSIX")):
        try:
            with open(locale_conf, encoding="utf-8") as f:
                found = re.search(r'^LANG="?([A-Za-z_.\-0-9]+)', f.read(), re.M)
            value = found.group(1) if found else ""
        except OSError:
            value = ""
    code = value[:2].lower()
    return code if code in LANGS else "en"


def preferences(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def choose(pref: str | None, system: str) -> str:
    return pref if pref in LANGS else system


current = "fr"
