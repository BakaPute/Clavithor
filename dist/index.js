const manifest = { "name": "OmniThor" };
const API_VERSION = 2;
const internalAPIConnection = window.__DECKY_SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED_deckyLoaderAPIInit;
if (!internalAPIConnection) {
    throw new Error('[@decky/api]: Failed to connect to loader API.');
}
let api;
try {
    api = internalAPIConnection.connect(API_VERSION, manifest.name);
} catch {
    api = internalAPIConnection.connect(1, manifest.name);
}
const call = api.call;
const toaster = api.toaster;
const definePlugin = (fn) => (...args) => fn(...args);

const getStatus = () => call("get_status");
const setEnabled = (enabled) => call("set_enabled", enabled);
const setMode = (mode) => call("set_mode", mode);
const runDiagnostics = () => call("run_diagnostics");
const checkUpdate = () => call("check_update");
const applyUpdate = () => call("apply_update");
const getDeadLsfg = () => call("get_dead_lsfg");
const nextMenu = () => call("next_menu");
const nextBrightness = () => call("next_brightness");
const steamBrightness = (percent) => call("steam_brightness", percent);

// Le panneau suit la langue de Steam ; il est écrit en français.
const LANG = ["en", "es", "de", "it"].indexOf((navigator.language || "fr").slice(0, 2));
const PANEL_TEXTS = {
    "Mise à jour": ["Update", "Actualización", "Update", "Aggiornamento"],
    "Vérification…": ["Checking…", "Comprobando…", "Prüfen…", "Controllo…"],
    "Installée. Decky redémarre…": ["Installed. Decky is restarting…", "Instalada. Decky se reinicia…", "Installiert. Decky startet neu…", "Installato. Decky si riavvia…"],
    "Nouvelle version": ["New version", "Nueva versión", "Neue Version", "Nuova versione"],
    "installée :": ["installed:", "instalada:", "installiert:", "installata:"],
    "À jour": ["Up to date", "Al día", "Aktuell", "Aggiornato"],
    "Installation…": ["Installing…", "Instalando…", "Installieren…", "Installazione…"],
    "Mettre à jour": ["Update", "Actualizar", "Aktualisieren", "Aggiorna"],
    "Rechercher une mise à jour": ["Check for updates", "Buscar actualización", "Nach Update suchen", "Cerca aggiornamenti"],
    "Mise à jour impossible : ": ["Update failed: ", "No se pudo actualizar: ", "Update fehlgeschlagen: ", "Aggiornamento fallito: "],
    "Impossible : ": ["Failed: ", "Imposible: ", "Fehlgeschlagen: ", "Impossibile: "],
    "Diagnostic : tout va bien": ["Diagnostics: all good", "Diagnóstico: todo bien", "Diagnose: alles in Ordnung", "Diagnosi: tutto bene"],
    "Saisie virtuelle, écran tactile et écran du bas fonctionnent.": ["Virtual input, touchscreen and bottom screen work.", "Entrada virtual, táctil y pantalla inferior funcionan.", "Eingabe, Touch und unterer Bildschirm funktionieren.", "Input virtuale, touch e schermo inferiore funzionano."],
    "Diagnostic : à vérifier": ["Diagnostics: check needed", "Diagnóstico: revisar", "Diagnose: bitte prüfen", "Diagnosi: da controllare"],
    "Erreur de diagnostic": ["Diagnostics error", "Error de diagnóstico", "Diagnosefehler", "Errore di diagnosi"],
    "Tableau de bord": ["Dashboard", "Panel de datos", "Übersicht", "Pannello"],
    "Jeu": ["Game", "Juego", "Spiel", "Gioco"],
    "Pavé tactile": ["Trackpad", "Panel táctil", "Touchpad", "Touchpad"],
    "Clavier": ["Keyboard", "Teclado", "Tastatur", "Tastiera"],
    "Mixte (pavé + clavier)": ["Split (trackpad + keyboard)", "Mixto (panel + teclado)", "Geteilt (Touchpad + Tastatur)", "Misto (touchpad + tastiera)"],
    "Accès rapide": ["Quick access", "Acceso rápido", "Schnellzugriff", "Accesso rapido"],
    "Réglages": ["Settings", "Ajustes", "Einstellungen", "Impostazioni"],
    "Écran du bas": ["Bottom screen", "Pantalla inferior", "Unterer Bildschirm", "Schermo inferiore"],
    "Activer": ["Enable", "Activar", "Aktivieren", "Attiva"],
    "Tous les réglages sont sur l'écran du bas, onglet Réglages": ["All settings are on the bottom screen, Settings tab", "Todos los ajustes están en la pantalla inferior, pestaña Ajustes", "Alle Einstellungen: unterer Bildschirm, Reiter Optionen", "Tutte le impostazioni sono sullo schermo inferiore, scheda Opzioni"],
    "Page affichée": ["Page shown", "Página mostrada", "Angezeigte Seite", "Pagina mostrata"],
    "Dépannage": ["Troubleshooting", "Solución de problemas", "Fehlerbehebung", "Risoluzione problemi"],
    "Test en cours…": ["Testing…", "Probando…", "Test läuft…", "Test in corso…"],
    "Lancer le diagnostic": ["Run diagnostics", "Ejecutar diagnóstico", "Diagnose starten", "Avvia diagnosi"]
};
const tr = (text) => (LANG >= 0 && PANEL_TEXTS[text]) ? PANEL_TEXTS[text][LANG] : text;

// --- panel logic (pure functions, tested by tests/test_panel_logic.cjs) ---
const HOLD_MS = 3000;
const HARDWARE_KEYS = ["vol_pct", "vol_muted", "top_bright_pct", "bot_bright_pct"];

// The 2 s status poll must not undo a change that was just made: for HOLD_MS after a control is touched, the value
// the user set wins over what the poll brought back (the driver may not have applied it yet).
function mergeStatus(prev, next, editedAt, now) {
    const held = (key) => key in editedAt && now - editedAt[key] < HOLD_MS;
    const out = { ...prev, ...next };
    for (const key of Object.keys(next)) {
        if (key !== "hardware_stats" && held(key)) out[key] = prev[key];
    }
    if (next.hardware_stats) {
        const before = prev.hardware_stats || {};
        const hw = { ...before, ...next.hardware_stats };
        for (const key of HARDWARE_KEYS) {
            if (held(key) && key in before) hw[key] = before[key];
        }
        out.hardware_stats = hw;
    }
    return out;
}

// A removed LSFG tool leaves "~/.lsfg" in a game's launch options, and the game then no longer starts. Takes those words
// out of the part before %command%; anything else, quoted text and game arguments included, belongs to the user.
// Returns null when there is nothing to change.
function withoutDead(options, dead) {
    const command = (options || "").indexOf("%command%");
    if (command < 0) return null;
    const words = new Set(dead.flatMap((path) => [path, `"${path}"`, `'${path}'`]));
    const prefix = options.slice(0, command);
    let cleaned = "";
    let offset = 0;
    for (const match of prefix.matchAll(/(?:[^\s"'\\]|\\.|"(?:[^"\\]|\\.)*"|'[^']*')+/g)) {
        if (!words.has(match[0])) continue;
        cleaned += prefix.slice(offset, match.index);
        offset = match.index + match[0].length;
        while (prefix[offset] === " " || prefix[offset] === "\t") offset++;
    }
    return offset ? cleaned + prefix.slice(offset) + options.slice(command) : null;
}

// Links the bottom screen to Steam's brightness. "display" is SteamClient.System.Display: it takes and gives 0 to 1.
// Steam's answer is always told, even when the level did not change: the bottom screen waits for it.
function brightnessLink(display, tell) {
    return {
        listen: () => display.RegisterForBrightnessChanges((now) => {
            if (now && Number.isFinite(now.flBrightness)) tell(Math.round(now.flBrightness * 100));
        }),
        serve: async (asked) => {
            if (!asked || asked === "?") return;
            const percent = Math.min(100, Math.max(1, Number(asked)));
            await display.SetBrightness(percent / 100);
            tell(percent);
        }
    };
}

// --- end panel logic ---

// The bottom screen asks for Steam's menus here, so that no keyboard shortcut reaches the game. A second press closes it.
function watchMenus() {
    let stopped = false;
    const open = (which) => {
        const win = DFL.Router && DFL.Router.WindowStore && DFL.Router.WindowStore.GamepadUIMainWindowInstance;
        const menus = win && win.MenuStore;
        const verb = menus && menus.m_eOpenSideMenu ? "CloseSideMenus" : which === "steam" ? "OpenMainMenu" : "OpenQuickAccessMenu";
        if (menus && typeof menus[verb] === "function") menus[verb]();
        else DFL.Navigation[verb]();
    };
    (async () => {
        while (!stopped) {
            try {
                const which = await nextMenu();
                if (which && !stopped) open(which);
            } catch (e) {
                console.error("[omnithor] menus:", e);
                await new Promise((done) => setTimeout(done, 5000));
            }
        }
    })();
    return () => { stopped = true; };
}

// The top screen's brightness belongs to Steam, which keeps it through sleep and restarts: the bottom screen asks for it here.
function watchBrightness() {
    let stopped = false;
    let handle = null;
    const tell = (percent) => { Promise.resolve(steamBrightness(percent)).catch(() => {}); };
    const link = brightnessLink(SteamClient.System.Display, tell);
    const listen = () => {  // registering gives the present level at once
        if (handle) handle.unregister();
        handle = link.listen();
    };
    (async () => {
        try {
            listen();
        } catch (e) {
            console.error("[omnithor] brightness:", e);
        }
        while (!stopped) {
            try {
                const asked = await nextBrightness();
                if (stopped) return;
                if (asked === "?") listen();
                else await link.serve(asked);
            } catch (e) {
                console.error("[omnithor] brightness:", e);
                await new Promise((done) => setTimeout(done, 5000));
            }
        }
    })();
    return () => { stopped = true; if (handle) handle.unregister(); };
}

// Only the games that have an OmniThor LSFG profile, and only while such a dead word is there.
function watchLaunchOptions() {
    const watched = new Map();
    let dead = [];
    let stopped = false;
    const check = (appid, details) => {
        const options = details && details.strLaunchOptions;
        const next = typeof options === "string" && dead.length ? withoutDead(options, dead) : null;
        const known = watched.get(appid);
        if (stopped || next === null || !known || known.fixed === options) return;
        known.fixed = options;
        console.log(`[omnithor] ${appid}: ${options} -> ${next}`);
        Promise.resolve(SteamClient.Apps.SetAppLaunchOptions(Number(appid), next)).catch(() => {});
    };
    const refresh = async () => {
        try {
            const found = await getDeadLsfg();
            if (stopped || !found) return;
            const changed = found.dead.join() !== dead.join();
            dead = found.dead;
            for (const [appid, known] of watched) {
                if (!changed && found.games.includes(appid)) continue;
                if (known.handle) known.handle.unregister();
                watched.delete(appid);
            }
            for (const appid of dead.length ? found.games : []) {
                if (watched.has(appid)) continue;
                watched.set(appid, {});
                const handle = SteamClient.Apps.RegisterForAppDetails(Number(appid), (details) => check(appid, details));
                watched.get(appid).handle = handle;
            }
        } catch (e) {
            console.error("[omnithor] launch options:", e);
        }
    };
    const timer = setInterval(refresh, 10000);
    refresh();
    return () => {
        stopped = true;
        clearInterval(timer);
        for (const known of watched.values()) if (known.handle) known.handle.unregister();
    };
}

function UpdateSection() {
    const [info, setInfo] = SP_REACT.useState(null);
    const [busy, setBusy] = SP_REACT.useState("");
    const run = async (label, action) => {
        setBusy(label);
        try {
            const res = await action();
            setInfo(res);
            if (res && res.error) toaster.toast({ title: "OmniThor", body: res.error });
        } catch (e) {
            toaster.toast({ title: "OmniThor", body: tr("Mise à jour impossible : ") + String(e) });
        } finally {
            setBusy("");
        }
    };
    SP_REACT.useEffect(() => { run("check", checkUpdate); }, []);
    const text = !info ? tr("Vérification…")
        : info.error ? info.error
        : info.updated ? tr("Installée. Decky redémarre…")
        : info.available ? `${tr("Nouvelle version")} ${info.latest} (${tr("installée :")} ${info.current})`
        : `${tr("À jour")} (${info.current})`;
    return SP_JSX.jsxs(DFL.PanelSection, {
        title: tr("Mise à jour"),
        children: [
            SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.Field, { label: "OmniThor", description: text }) }),
            SP_JSX.jsx(DFL.PanelSectionRow, {
                children: SP_JSX.jsx(DFL.ButtonItem, {
                    layout: "below",
                    disabled: busy !== "",
                    onClick: () => (info && info.available) ? run("apply", applyUpdate) : run("check", checkUpdate),
                    children: busy === "apply" ? tr("Installation…") : busy === "check" ? tr("Vérification…")
                        : (info && info.available) ? tr("Mettre à jour") : tr("Rechercher une mise à jour")
                })
            })
        ]
    });
}

function Content() {
    const [status, setStatus] = SP_REACT.useState({ enabled: false, mode: "trackpad" });
    const [loading, setLoading] = SP_REACT.useState(true);
    const [busy, setBusy] = SP_REACT.useState(false);
    const [diagRunning, setDiagRunning] = SP_REACT.useState(false);
    const editedAt = SP_REACT.useRef({});

    const refreshStatus = SP_REACT.useCallback(async () => {
        try {
            const s = await getStatus();
            if (s) setStatus((prev) => mergeStatus(prev, s, editedAt.current, Date.now()));
        } catch (e) {
            console.error("[omnithor] getStatus:", e);
        } finally {
            setLoading(false);
        }
    }, []);

    SP_REACT.useEffect(() => {
        refreshStatus();
        const interval = setInterval(refreshStatus, 2000);
        return () => clearInterval(interval);
    }, [refreshStatus]);

    const change = async (key, value, send) => {
        editedAt.current[key] = Date.now();
        setStatus((prev) => ({ ...prev, [key]: value }));
        try {
            await send(value);
        } catch (e) {
            toaster.toast({ title: "OmniThor", body: tr("Impossible : ") + String(e) });
            delete editedAt.current[key];
            refreshStatus();
        }
    };

    const diagnose = async () => {
        setDiagRunning(true);
        try {
            const rep = await runDiagnostics();
            toaster.toast(rep && rep.all_passed
                ? { title: tr("Diagnostic : tout va bien"), body: tr("Saisie virtuelle, écran tactile et écran du bas fonctionnent.") }
                : { title: tr("Diagnostic : à vérifier"), body: JSON.stringify(rep?.checks || {}) });
        } catch (e) {
            toaster.toast({ title: tr("Erreur de diagnostic"), body: String(e) });
        } finally {
            setDiagRunning(false);
        }
    };

    const modeOptions = [
        { data: "dash", label: tr("Tableau de bord") },
        { data: "game", label: tr("Jeu") },
        { data: "trackpad", label: tr("Pavé tactile") },
        { data: "keyboard", label: tr("Clavier") },
        { data: "split", label: tr("Mixte (pavé + clavier)") },
        { data: "quick", label: tr("Accès rapide") },
        { data: "kvm", label: "IPKVM" },
        { data: "settings", label: tr("Réglages") }
    ];

    return SP_JSX.jsxs(SP_JSX.Fragment, {
        children: [
            SP_JSX.jsxs(DFL.PanelSection, {
                title: tr("Écran du bas"),
                children: [
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.ToggleField, {
                            label: tr("Activer"),
                            description: tr("Tous les réglages sont sur l'écran du bas, onglet Réglages"),
                            checked: status.enabled,
                            disabled: loading || busy,
                            onChange: async (val) => {
                                setBusy(true);
                                await change("enabled", val, setEnabled);
                                setBusy(false);
                            }
                        })
                    }),
                    status.enabled && SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.Field, {
                            label: tr("Page affichée"),
                            childrenLayout: "below",
                            childrenContainerWidth: "max",
                            children: SP_JSX.jsx(DFL.Dropdown, {
                                selectedOption: status.mode,
                                rgOptions: modeOptions,
                                onChange: (opt) => change("mode", opt.data, setMode)
                            })
                        })
                    })
                ]
            }),
            SP_JSX.jsx(UpdateSection, {}),
            SP_JSX.jsx(DFL.PanelSection, {
                title: tr("Dépannage"),
                children: SP_JSX.jsx(DFL.PanelSectionRow, {
                    children: SP_JSX.jsx(DFL.ButtonItem, {
                        layout: "below",
                        disabled: diagRunning,
                        onClick: diagnose,
                        children: diagRunning ? tr("Test en cours…") : tr("Lancer le diagnostic")
                    })
                })
            })
        ]
    });
}

const index = definePlugin((serverApi) => {
    const stopWatching = watchLaunchOptions();
    const stopMenus = watchMenus();
    const stopBrightness = watchBrightness();
    return {
        name: "OmniThor",
        content: SP_JSX.jsx(Content, {}),
        icon: SP_JSX.jsx("svg", {
            xmlns: "http://www.w3.org/2000/svg",
            viewBox: "0 0 24 24",
            width: "24",
            height: "24",
            fill: "none",
            stroke: "currentColor",
            strokeWidth: "2",
            strokeLinecap: "round",
            strokeLinejoin: "round",
            children: [
                SP_JSX.jsx("rect", { x: "2", y: "4", width: "20", height: "16", rx: "3" }),
                SP_JSX.jsx("path", { d: "M6 8h.01M10 8h.01M14 8h.01M18 8h.01M8 12h.01M12 12h.01M16 12h.01M7 16h10" })
            ]
        }),
        onDismount() { stopWatching(); stopMenus(); stopBrightness(); }
    };
});

export { index as default };
