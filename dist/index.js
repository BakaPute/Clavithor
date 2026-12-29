const manifest = { "name": "Clavithor" };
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
const setSettings = (settings) => call("set_settings", settings);
const setVolume = (volume) => call("set_volume", volume);
const toggleMute = () => call("toggle_mute");
const setBrightness = (target, percent) => call("set_brightness", target, percent);
const setPenMode = (mode) => call("set_pen_mode", mode);
const runDiagnostics = () => call("run_diagnostics");
const checkUpdate = () => call("check_update");
const applyUpdate = () => call("apply_update");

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

// A slider fires onChange for every step. Send the first value at once, then at most one more per gapMs, always the
// latest, so a drag costs a handful of backend calls instead of dozens. flush() sends what is still waiting.
function makeThrottle(setTimer, gapMs) {
    const slots = {};
    function next(key) {
        const slot = slots[key];
        if (!slot) return;
        if (slot.pending) {
            const send = slot.pending;
            slot.pending = null;
            slot.timer = setTimer(() => next(key), gapMs);
            send();
        } else {
            delete slots[key];
        }
    }
    function throttled(key, send) {
        const slot = slots[key];
        if (slot) {
            slot.pending = send;
            return;
        }
        slots[key] = { pending: null, timer: setTimer(() => next(key), gapMs) };
        send();
    }
    throttled.flush = () => {
        for (const key of Object.keys(slots)) {
            const slot = slots[key];
            if (slot.pending) {
                const send = slot.pending;
                slot.pending = null;
                send();
            }
        }
    };
    return throttled;
}
// --- end panel logic ---

function UpdateSection() {
    const [info, setInfo] = SP_REACT.useState(null);
    const [busy, setBusy] = SP_REACT.useState("");
    const run = async (label, action) => {
        setBusy(label);
        try {
            const res = await action();
            setInfo(res);
            if (res && res.error) toaster.toast({ title: "Clavithor", body: res.error });
        } catch (e) {
            toaster.toast({ title: "Clavithor", body: "Mise à jour impossible : " + String(e) });
        } finally {
            setBusy("");
        }
    };
    SP_REACT.useEffect(() => { run("check", checkUpdate); }, []);
    const text = !info ? "Vérification…"
        : info.error ? info.error
        : info.updated ? "Installée. Decky redémarre…"
        : info.available ? `Nouvelle version ${info.latest} (installée : ${info.current})`
        : `À jour (${info.current})`;
    return SP_JSX.jsxs(DFL.PanelSection, {
        title: "Mise à jour",
        children: [
            SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.Field, { label: "Clavithor", description: text }) }),
            SP_JSX.jsx(DFL.PanelSectionRow, {
                children: SP_JSX.jsx(DFL.ButtonItem, {
                    layout: "below",
                    disabled: busy !== "",
                    onClick: () => (info && info.available) ? run("apply", applyUpdate) : run("check", checkUpdate),
                    children: busy === "apply" ? "Installation…" : busy === "check" ? "Vérification…"
                        : (info && info.available) ? "Mettre à jour" : "Rechercher une mise à jour"
                })
            })
        ]
    });
}

function Content() {
    const [status, setStatus] = SP_REACT.useState({
        enabled: false,
        mode: "trackpad",
        sensitivity: 1.5,
        glide: true,
        friction: 5,
        scroll_speed: 3,
        tap_to_click: true,
        long_press_right_click: false,
        long_press_delay_ms: 450,
        two_finger_right_click: true,
        three_finger_middle_click: false,
        three_finger_swipe_enabled: false,
        mirror_dim: false,
        keyboard_repeat_delay_ms: 350,
        keyboard_repeat_interval_ms: 60,
        keyboard_caps_window_ms: 350,
        gleipnir_ribbon: false,
        gleipnir_available: false,
        ps_mode_auto: true,
        ps_focused: false,
        haptics: true,
        haptics_available: false,
        pen_mode: "off",
        telemetry: {},
        hardware_stats: {},
        touch_device: "",
        state: "IDLE"
    });
    const [loading, setLoading] = SP_REACT.useState(true);
    const [inFlight, setInFlight] = SP_REACT.useState(false);
    const [diagRunning, setDiagRunning] = SP_REACT.useState(false);
    const editedAt = SP_REACT.useRef({});
    const sendRef = SP_REACT.useRef(null);
    if (sendRef.current === null) sendRef.current = makeThrottle((fn, ms) => setTimeout(fn, ms), 120);
    const markEdited = (key) => { editedAt.current[key] = Date.now(); };

    const refreshStatus = SP_REACT.useCallback(async () => {
        if (inFlight) return;
        try {
            const s = await getStatus();
            if (s && !inFlight) setStatus((prev) => mergeStatus(prev, s, editedAt.current, Date.now()));
        } catch (e) {
            console.error("[touch-master] getStatus error:", e);
        } finally {
            setLoading(false);
        }
    }, [inFlight]);

    SP_REACT.useEffect(() => {
        refreshStatus();
        const interval = setInterval(refreshStatus, 2000);
        return () => {
            clearInterval(interval);
            sendRef.current.flush();
        };
    }, [refreshStatus]);

    const handleToggleEnabled = async (val) => {
        setInFlight(true);
        setStatus((prev) => ({ ...prev, enabled: val }));
        try {
            const res = await setEnabled(val);
            if (res) setStatus((prev) => ({ ...prev, ...res }));
        } catch (e) {
            toaster.toast({ title: "Clavithor", body: "Activation impossible : " + String(e) });
            refreshStatus();
        } finally {
            setInFlight(false);
        }
    };

    const handleModeChange = async (newMode) => {
        markEdited("mode");
        setStatus((prev) => ({ ...prev, mode: newMode }));
        try {
            await setMode(newMode);
        } catch (e) {
            toaster.toast({ title: "Clavithor", body: "Changement de mode impossible : " + String(e) });
            refreshStatus();
        }
    };

    const updateSetting = async (key, val) => {
        markEdited(key);
        setStatus((prev) => ({ ...prev, [key]: val }));
        sendRef.current(key, async () => {
            try {
                await setSettings({ [key]: val });
            } catch (e) {
                console.error(`[touch-master] setSettings (${key}) error:`, e);
            }
            // two settings exclude each other in the driver (press-and-hold / two-finger right click): pick up the other one
            setTimeout(refreshStatus, 700);
        });
    };

    const handleVolumeChange = async (val) => {
        const rounded = Math.round(val);
        markEdited("vol_pct");
        setStatus((prev) => ({
            ...prev,
            hardware_stats: { ...prev.hardware_stats, vol_pct: rounded }
        }));
        sendRef.current("vol_pct", async () => {
            try {
                await setVolume(rounded);
            } catch (e) {
                console.error("[touch-master] setVolume error:", e);
            }
        });
    };

    const handlePenMode = async (mode) => {
        markEdited("pen_mode");
        setStatus((prev) => ({ ...prev, pen_mode: mode }));
        try {
            await setPenMode(mode);
        } catch (e) {
            console.error("[touch-master] setPenMode error:", e);
        }
    };

    const handleMuteToggle = async () => {
        markEdited("vol_muted");
        setStatus((prev) => ({
            ...prev,
            hardware_stats: { ...prev.hardware_stats, vol_muted: !(prev.hardware_stats || {}).vol_muted }
        }));
        try {
            const res = await toggleMute();
            if (res && res.vol_muted !== undefined) {
                setStatus((prev) => ({
                    ...prev,
                    hardware_stats: { ...prev.hardware_stats, vol_muted: res.vol_muted }
                }));
            }
        } catch (e) {
            console.error("[touch-master] toggleMute error:", e);
        }
    };

    const handleTopBrightnessChange = async (val) => {
        const rounded = Math.round(val);
        markEdited("top_bright_pct");
        setStatus((prev) => ({
            ...prev,
            hardware_stats: { ...prev.hardware_stats, top_bright_pct: rounded }
        }));
        sendRef.current("top_bright_pct", async () => {
            try {
                await setBrightness("top", rounded);
            } catch (e) {
                console.error("[touch-master] setBrightness top error:", e);
            }
        });
    };

    const handleBotBrightnessChange = async (val) => {
        const rounded = Math.round(val);
        markEdited("bot_bright_pct");
        setStatus((prev) => ({
            ...prev,
            hardware_stats: { ...prev.hardware_stats, bot_bright_pct: rounded }
        }));
        sendRef.current("bot_bright_pct", async () => {
            try {
                await setBrightness("bottom", rounded);
            } catch (e) {
                console.error("[touch-master] setBrightness bot error:", e);
            }
        });
    };

    const handleRunDiagnostics = async () => {
        setDiagRunning(true);
        try {
            const rep = await runDiagnostics();
            if (rep && rep.all_passed) {
                toaster.toast({
                    title: "Diagnostic : tout va bien",
                    body: "Saisie virtuelle, écran tactile et écran du bas fonctionnent."
                });
            } else {
                toaster.toast({
                    title: "Diagnostic : à vérifier",
                    body: JSON.stringify(rep?.checks || {})
                });
            }
        } catch (e) {
            toaster.toast({ title: "Erreur de diagnostic", body: String(e) });
        } finally {
            setDiagRunning(false);
            refreshStatus();
        }
    };

    const modeOptions = [
        { data: "trackpad", label: "Pavé tactile" },
        { data: "split", label: "Mixte (pavé + clavier)" },
        { data: "keyboard", label: "Clavier" },
        { data: "settings", label: "Accès rapide" },
        { data: "ps", label: "Pavé PS (Chiaki-NG)" }
    ];

    const telem = status.telemetry || {};
    const hw = status.hardware_stats || {};

    return SP_JSX.jsxs(SP_JSX.Fragment, {
        children: [
            SP_JSX.jsxs(DFL.PanelSection, {
                title: "Clavithor : mode et état",
                children: [
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.ToggleField, {
                            label: "Activer l'écran du bas",
                            description: "Fait de l'écran du bas un pavé tactile et un clavier",
                            checked: status.enabled,
                            disabled: loading || inFlight,
                            onChange: handleToggleEnabled
                        })
                    }),
                    status.enabled && SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.ToggleField, {
                            label: "Vibrations",
                            description: status.haptics_available
                                ? "Une courte vibration à chaque clic, touche et bouton"
                                : "Une courte vibration à chaque clic et touche (moteur de vibration introuvable)",
                            checked: status.haptics ?? true,
                            onChange: (val) => updateSetting("haptics", val)
                        })
                    }),
                    status.enabled && SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.Field, {
                            label: "Mode de saisie",
                            childrenLayout: "below",
                            childrenContainerWidth: "max",
                            children: SP_JSX.jsx(DFL.Dropdown, {
                                selectedOption: status.mode,
                                rgOptions: modeOptions,
                                onChange: (opt) => handleModeChange(opt.data)
                            })
                        })
                    })
                ]
            }),
            status.enabled && SP_JSX.jsxs(DFL.PanelSection, {
                title: "Volume et luminosité",
                children: [
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.SliderField, {
                            label: `Volume : ${hw.vol_pct ?? 40} %` + (hw.vol_muted ? " [COUPÉ]" : ""),
                            value: hw.vol_pct ?? 40,
                            min: 0,
                            max: 100,
                            step: 5,
                            showValue: true,
                            onChange: handleVolumeChange
                        })
                    }),
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.ToggleField, {
                            label: "Couper le son",
                            checked: hw.vol_muted ?? false,
                            onChange: handleMuteToggle
                        })
                    }),
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.SliderField, {
                            label: `Luminosité du haut : ${hw.top_bright_pct ?? 100} %`,
                            value: hw.top_bright_pct ?? 100,
                            min: 1,
                            max: 100,
                            step: 5,
                            showValue: true,
                            onChange: handleTopBrightnessChange
                        })
                    }),
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.SliderField, {
                            label: `Luminosité du bas : ${hw.bot_bright_pct ?? 100} %`,
                            value: hw.bot_bright_pct ?? 100,
                            min: 1,
                            max: 100,
                            step: 5,
                            showValue: true,
                            onChange: handleBotBrightnessChange
                        })
                    })
                ]
            }),
            status.enabled && status.mode !== "keyboard" && status.mode !== "settings" && SP_JSX.jsxs(DFL.PanelSection, {
                title: "Pavé tactile et pointeur",
                children: [
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.SliderField, {
                            label: `Vitesse du pointeur : ${status.sensitivity}x`,
                            value: status.sensitivity,
                            min: 0.15,
                            max: 1.6,
                            step: 0.05,
                            showValue: true,
                            onChange: (val) => updateSetting("sensitivity", Math.round(val * 100) / 100)
                        })
                    }),
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.ToggleField, {
                            label: "Inertie du curseur",
                            description: "Le curseur continue sur sa lancée après un geste vif",
                            checked: status.glide,
                            onChange: (val) => updateSetting("glide", val)
                        })
                    }),
                    status.glide && SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.SliderField, {
                            label: `Freinage : ${status.friction ?? 5}/10 ` + (status.friction <= 3 ? "(glissant)" : status.friction >= 8 ? "(freiné)" : "(équilibré)"),
                            description: "Vitesse à laquelle le curseur s'arrête après un geste vif",
                            value: status.friction ?? 5,
                            min: 1,
                            max: 10,
                            step: 1,
                            showValue: true,
                            onChange: (val) => updateSetting("friction", Math.round(val))
                        })
                    }),
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.SliderField, {
                            label: `Vitesse de défilement : ${status.scroll_speed ?? 3}/5`,
                            description: "De précis à rapide",
                            value: status.scroll_speed ?? 3,
                            min: 1,
                            max: 5,
                            step: 1,
                            showValue: true,
                            onChange: (val) => updateSetting("scroll_speed", Math.round(val))
                        })
                    })
                ]
            }),
            status.enabled && status.mode !== "keyboard" && status.mode !== "settings" && SP_JSX.jsxs(DFL.PanelSection, {
                title: "Gestes et clics",
                children: [
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.ToggleField, {
                            label: "Toucher pour cliquer",
                            description: "Un doigt : clic gauche",
                            checked: status.tap_to_click ?? true,
                            onChange: (val) => updateSetting("tap_to_click", val)
                        })
                    }),
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.ToggleField, {
                            label: "Appui long pour le clic droit",
                            description: "Garder un doigt immobile fait un clic droit",
                            checked: status.long_press_right_click ?? false,
                            onChange: (val) => updateSetting("long_press_right_click", val)
                        })
                    }),
                    (status.long_press_right_click ?? false) && SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.SliderField, {
                            label: `Durée de l'appui long : ${status.long_press_delay_ms ?? 450} ms`,
                            value: status.long_press_delay_ms ?? 450,
                            min: 250,
                            max: 900,
                            step: 50,
                            showValue: true,
                            onChange: (val) => updateSetting("long_press_delay_ms", Math.round(val))
                        })
                    }),
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.ToggleField, {
                            label: "Clic droit à deux doigts",
                            description: "Toucher à deux doigts : clic droit",
                            checked: status.two_finger_right_click ?? true,
                            onChange: (val) => updateSetting("two_finger_right_click", val)
                        })
                    }),
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.ToggleField, {
                            label: "Clic central à trois doigts",
                            description: "Toucher à trois doigts : clic central",
                            checked: status.three_finger_middle_click ?? false,
                            onChange: (val) => updateSetting("three_finger_middle_click", val)
                        })
                    }),
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.ToggleField, {
                            label: "Balayages à trois doigts",
                            description: "Haut : Super/Steam, bas : Échap, côtés : Alt+Tab",
                            checked: status.three_finger_swipe_enabled ?? false,
                            onChange: (val) => updateSetting("three_finger_swipe_enabled", val)
                        })
                    })
                ]
            }),
            SP_JSX.jsxs(DFL.PanelSection, {
                title: "Écrans",
                children: [
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.ToggleField, {
                            label: "Assombrir le bas avec le haut",
                            description: "Assombrit l'écran du bas après le délai de Steam (Paramètres > Affichage), rétabli à la première action",
                            checked: status.mirror_dim ?? false,
                            onChange: (val) => updateSetting("mirror_dim", val)
                        })
                    }),
                    (status.gleipnir_available || status.gleipnir_ribbon) && SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.ToggleField, {
                            label: "Afficher Gleipnir dans le bandeau",
                            description: "La batterie indique la limite de charge à 80 %, et l'accès rapide affiche l'état de Gleipnir. Lecture seule.",
                            checked: status.gleipnir_ribbon ?? false,
                            onChange: (val) => updateSetting("gleipnir_ribbon", val)
                        })
                    }),
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.ToggleField, {
                            label: "Pavé PS quand Chiaki-NG est au premier plan",
                            description: status.ps_focused
                                ? "Chiaki-NG est au premier plan : l'écran du bas est le pavé PS5, avec les boutons Create, PS, Options et Micro"
                                : "Passe l'écran du bas en pavé PS5 pendant que Chiaki-NG diffuse, puis revient",
                            checked: status.ps_mode_auto ?? true,
                            onChange: (val) => updateSetting("ps_mode_auto", val)
                        })
                    })
                ]
            }),
            status.enabled && SP_JSX.jsxs(DFL.PanelSection, {
                title: "Clavier",
                children: [
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.SliderField, {
                            label: `Délai avant répétition : ${status.keyboard_repeat_delay_ms ?? 350} ms`,
                            value: status.keyboard_repeat_delay_ms ?? 350,
                            min: 150,
                            max: 800,
                            step: 50,
                            showValue: true,
                            onChange: (val) => updateSetting("keyboard_repeat_delay_ms", Math.round(val))
                        })
                    }),
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.SliderField, {
                            label: `Intervalle de répétition : ${status.keyboard_repeat_interval_ms ?? 60} ms`,
                            value: status.keyboard_repeat_interval_ms ?? 60,
                            min: 20,
                            max: 200,
                            step: 10,
                            showValue: true,
                            onChange: (val) => updateSetting("keyboard_repeat_interval_ms", Math.round(val))
                        })
                    }),
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.SliderField, {
                            label: `Double appui pour Verr. Maj : ${status.keyboard_caps_window_ms ?? 350} ms`,
                            value: status.keyboard_caps_window_ms ?? 350,
                            min: 150,
                            max: 800,
                            step: 50,
                            showValue: true,
                            onChange: (val) => updateSetting("keyboard_caps_window_ms", Math.round(val))
                        })
                    })
                ]
            }),
            status.enabled && SP_JSX.jsxs(DFL.PanelSection, {
                title: "Stylet",
                children: [
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.ToggleField, {
                            label: "Mode stylet",
                            description: "Pour un stylet : toucher déplace, double toucher clique, maintenir fait un clic droit, les bords font défiler. Gestes désactivés.",
                            checked: (status.pen_mode ?? "off") !== "off",
                            onChange: (val) => handlePenMode(val ? ((status.pen_mode ?? "off") === "pen_plus" ? "pen_plus" : "pen") : "off")
                        })
                    }),
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.ToggleField, {
                            label: "Stylet +",
                            description: (status.pen_mode ?? "off") === "pen_plus"
                                ? (status.cursor_stay_visible_active
                                    ? "Activé : le mode jeu ne cache plus le pointeur."
                                    : "Activé, mais il faut redémarrer le mode jeu pour l'appliquer.")
                                : "Garde aussi le pointeur visible en mode jeu. Prend effet au prochain démarrage du mode jeu.",
                            checked: (status.pen_mode ?? "off") === "pen_plus",
                            onChange: (val) => handlePenMode(val ? "pen_plus" : ((status.pen_mode ?? "off") === "off" ? "off" : "pen"))
                        })
                    })
                ]
            }),
            SP_JSX.jsx(UpdateSection, {}),
            SP_JSX.jsxs(DFL.PanelSection, {
                title: "Diagnostic et mesures",
                children: [
                    status.enabled && SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.Field, {
                            label: "État du système",
                            description: `Batterie : ${hw.bat_cap ?? 0}% (${hw.bat_watts ?? 0}W) | CPU: ${hw.cpu_load ?? 0}% (${hw.cpu_temp ?? 0}°C) | GPU: ${hw.gpu_mhz ?? 0}M (${hw.gpu_temp ?? 0}°C) | RAM: ${hw.ram_used_gb ?? 0}/${hw.ram_total_gb ?? 0}G`
                        })
                    }),
                    status.enabled && SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.Field, {
                            label: "Statistiques de saisie",
                            description: `Mouvements : ${telem.mouse_moves || 0} | Défilements : ${telem.scrolls || 0} | Clics : ${(telem.clicks_left || 0) + (telem.clicks_right || 0)} | Touches : ${telem.keystrokes || 0}`
                        })
                    }),
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.ButtonItem, {
                            layout: "below",
                            disabled: diagRunning,
                            onClick: handleRunDiagnostics,
                            children: diagRunning ? "Test en cours…" : "Lancer le diagnostic"
                        })
                    })
                ]
            })
        ]
    });
}

const index = definePlugin((serverApi) => {
    return {
        name: "Clavithor",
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
        onDismount() {}
    };
});

export { index as default };
