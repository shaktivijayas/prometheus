import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");

const checks = {
  format_25_minutes: (m) => {
    assert.equal(m.format(1500), "25:00");
  },
  format_pads: (m) => {
    assert.equal(m.format(65), "01:05");
  },
  format_zero: (m) => {
    assert.equal(m.format(0), "00:00");
  },
  format_59_59: (m) => {
    assert.equal(m.format(3599), "59:59");
  },
  tick_counts_down: (m) => {
    assert.deepEqual(m.tick({ remaining: 10, running: true }), { remaining: 9, running: true });
  },
  tick_paused: (m) => {
    assert.deepEqual(m.tick({ remaining: 10, running: false }), { remaining: 10, running: false });
  },
  tick_stops_at_zero: (m) => {
    assert.deepEqual(m.tick({ remaining: 1, running: true }), { remaining: 0, running: false });
  },
  tick_never_below_zero: (m) => {
    assert.equal(m.tick({ remaining: 0, running: true }).remaining, 0);
  },
  tick_returns_new_state: (m) => {
    const s = { remaining: 10, running: true }; const t = m.tick(s); assert.notEqual(t, s); assert.deepEqual(s, { remaining: 10, running: true });
  },
};
const name = process.argv[3];
if (!(name in checks)) {
  console.error(`unknown check ${name}`);
  process.exit(2);
}
const dir = mkdtempSync(join(tmpdir(), "logic-"));
const copy = join(dir, "logic.mjs");
copyFileSync(join(process.argv[2], "logic.js"), copy);
const m = await import(pathToFileURL(copy).href);
await checks[name](m);
console.log("ok");
