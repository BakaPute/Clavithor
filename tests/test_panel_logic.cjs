// Tests for the Decky panel's pure helpers (run: node tests/test_panel_logic.cjs). Loads only the block between the
// "panel logic" markers of dist/index.js; the rest of that file needs Decky's runtime.
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const assert = require("assert");

const src = fs.readFileSync(path.join(__dirname, "..", "dist", "index.js"), "utf8");
const start = src.indexOf("// --- panel logic");
const end = src.indexOf("// --- end panel logic ---");
assert(start >= 0 && end > start, "panel logic markers not found");
const ctx = vm.createContext({});
vm.runInContext(src.slice(start, end) + "\nthis.mergeStatus = mergeStatus; this.HOLD_MS = HOLD_MS; this.withoutDead = withoutDead; this.brightnessLink = brightnessLink;", ctx);
const { mergeStatus, HOLD_MS, withoutDead, brightnessLink } = ctx;

let passed = 0;
function test(name, fn) {
    fn();
    passed += 1;
    console.log("ok", name);
}

test("a poll does not undo a value that was just set", () => {
    const prev = { sensitivity: 2.0, glide: true, hardware_stats: { bot_bright_pct: 70, vol_pct: 30 } };
    const next = { sensitivity: 1.5, glide: true, hardware_stats: { bot_bright_pct: 40, vol_pct: 30 } };
    const out = mergeStatus(prev, next, { sensitivity: 1000, bot_bright_pct: 1000 }, 1000 + 500);
    assert.strictEqual(out.sensitivity, 2.0);
    assert.strictEqual(out.hardware_stats.bot_bright_pct, 70);
    assert.strictEqual(out.hardware_stats.vol_pct, 30);
});

test("after the hold the poll wins again", () => {
    const prev = { sensitivity: 2.0, hardware_stats: { bot_bright_pct: 70 } };
    const next = { sensitivity: 1.5, hardware_stats: { bot_bright_pct: 40 } };
    const out = mergeStatus(prev, next, { sensitivity: 1000, bot_bright_pct: 1000 }, 1000 + HOLD_MS + 1);
    assert.strictEqual(out.sensitivity, 1.5);
    assert.strictEqual(out.hardware_stats.bot_bright_pct, 40);
});

test("untouched values always follow the poll, and missing stats do not crash", () => {
    assert.strictEqual(mergeStatus({ mode: "trackpad" }, { mode: "keyboard" }, {}, 5).mode, "keyboard");
    const out = mergeStatus({}, { hardware_stats: { vol_pct: 10 } }, { vol_pct: 4 }, 5);
    assert.strictEqual(out.hardware_stats.vol_pct, 10);            // nothing local to keep
    assert.strictEqual(mergeStatus({ a: 1 }, {}, {}, 5).a, 1);
});

test("Steam gets the brightness between 0 and 1, and what it shows comes back", () => {
    const set = [], told = [];
    let listener = null;
    const display = { SetBrightness: (v) => { set.push(v); }, RegisterForBrightnessChanges: (f) => { listener = f; return { unregister() {} }; } };
    const link = brightnessLink(display, (p) => told.push(p));
    link.listen();
    listener({ flBrightness: 0.6399999856948853 });
    listener(null);
    listener({});
    assert.deepStrictEqual(told, [64]);
    for (const asked of ["40", "", "?", "0"]) link.serve(asked);
    assert.deepStrictEqual(set, [0.4, 0.01]);
});

test("a removed LSFG tool is taken out of the launch options, nothing else", () => {
    const launcher = "/usr/libexec/armada/armada-game-launch";
    const dead = ["~/.lsfg", "$HOME/.lsfg", "/home/armada/.lsfg", "~/lsfg"];
    for (const [options, expected] of [
        [`~/lsfg ${launcher} %command%`, `${launcher} %command%`],
        [`FOO=1 ~/.lsfg ${launcher} %command% -windowed`, `FOO=1 ${launcher} %command% -windowed`],
        [`FOO="a  b" "/home/armada/.lsfg" ${launcher} ~/lsfg %command%`, `FOO="a  b" ${launcher} %command%`],
        ["$HOME/.lsfg %command%", "%command%"]
    ]) {
        assert.strictEqual(withoutDead(options, dead), expected);
        assert.strictEqual(withoutDead(expected, dead), null);
    }
    for (const options of ["", undefined, "-windowed", "~/lsfg", `${launcher} %command%`, `${launcher} %command% ~/lsfg`,
        `LOG=~/.lsfg ${launcher} %command%`, `NOTE="see ~/.lsfg here" ${launcher} %command%`, `~/.lsfg-other %command%`]) {
        assert.strictEqual(withoutDead(options, dead), null, options);
    }
    assert.strictEqual(withoutDead("~/lsfg %command%", []), null);
});

test("a menu asked by the bottom screen opens in Steam's main window, and closes the second time", () => {
    const from = src.indexOf("function watchMenus()"), to = src.indexOf("\n}\n", from) + 3;
    const seen = [];
    const menus = { m_eOpenSideMenu: 0, OpenMainMenu: () => seen.push("main"), OpenQuickAccessMenu: () => seen.push("quick"), CloseSideMenus: () => seen.push("close") };
    const DFL = { Router: { WindowStore: { GamepadUIMainWindowInstance: { MenuStore: menus } } } };
    const open = vm.runInNewContext("(" + src.slice(from, to).match(/const open = ([\s\S]*?\n    \});?\n|const open = ([\s\S]*?\n    \});/)[0].replace("const open = ", "").replace(/;\s*$/, "") + ")", { DFL });
    open("steam"); open("quick"); menus.m_eOpenSideMenu = 2; open("quick");
    DFL.Router = null; DFL.Navigation = { OpenMainMenu: () => seen.push("nav") }; open("steam");
    assert.deepStrictEqual(seen, ["main", "quick", "close", "nav"]);
});

console.log(`${passed} panel checks passed`);
