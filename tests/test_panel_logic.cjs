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
vm.runInContext(src.slice(start, end) + "\nthis.mergeStatus = mergeStatus; this.HOLD_MS = HOLD_MS;", ctx);
const { mergeStatus, HOLD_MS } = ctx;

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

console.log(`${passed} panel checks passed`);
