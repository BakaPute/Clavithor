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
            console.error("[clavithor] getStatus:", e);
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
            toaster.toast({ title: "Clavithor", body: "Impossible : " + String(e) });
            delete editedAt.current[key];
            refreshStatus();
        }
    };

    const diagnose = async () => {
        setDiagRunning(true);
        try {
            const rep = await runDiagnostics();
            toaster.toast(rep && rep.all_passed
                ? { title: "Diagnostic : tout va bien", body: "Saisie virtuelle, écran tactile et écran du bas fonctionnent." }
                : { title: "Diagnostic : à vérifier", body: JSON.stringify(rep?.checks || {}) });
        } catch (e) {
            toaster.toast({ title: "Erreur de diagnostic", body: String(e) });
        } finally {
            setDiagRunning(false);
        }
    };

    const modeOptions = [
        { data: "dash", label: "Tableau de bord" },
        { data: "game", label: "Jeu" },
        { data: "trackpad", label: "Pavé tactile" },
        { data: "keyboard", label: "Clavier" },
        { data: "split", label: "Mixte (pavé + clavier)" },
        { data: "quick", label: "Accès rapide" },
        { data: "kvm", label: "IPKVM" },
        { data: "settings", label: "Réglages" }
    ];

    return SP_JSX.jsxs(SP_JSX.Fragment, {
        children: [
            SP_JSX.jsxs(DFL.PanelSection, {
                title: "Écran du bas",
                children: [
                    SP_JSX.jsx(DFL.PanelSectionRow, {
                        children: SP_JSX.jsx(DFL.ToggleField, {
                            label: "Activer",
                            description: "Tous les réglages sont sur l'écran du bas, onglet Réglages",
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
                            label: "Page affichée",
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
                title: "Dépannage",
                children: SP_JSX.jsx(DFL.PanelSectionRow, {
                    children: SP_JSX.jsx(DFL.ButtonItem, {
                        layout: "below",
                        disabled: diagRunning,
                        onClick: diagnose,
                        children: diagRunning ? "Test en cours…" : "Lancer le diagnostic"
                    })
                })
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
