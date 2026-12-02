import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");
const E = (m) => m.addEntry(m.addEntry(m.addEntry([], "2025-02-03", 4, "ok"), "2025-02-01", 2, "meh"), "2025-02-03", 5, "great");
const checks = {
  sorted_and_replaced: (m) => {
    assert.deepEqual(E(m).map((x) => [x.date, x.mood]), [["2025-02-01", 2], ["2025-02-03", 5]]);
  },
  add_new_array: (m) => {
    const a = []; const b = m.addEntry(a, "2025-01-01", 3, ""); assert.notEqual(b, a); assert.equal(a.length, 0);
  },
  mood_too_high_ignored: (m) => {
    assert.equal(m.addEntry(E(m), "2025-02-04", 9, "").length, 2);
  },
  mood_too_low_ignored: (m) => {
    assert.equal(m.addEntry(E(m), "2025-02-04", 0, "").length, 2);
  },
  mood_bounds_allowed: (m) => {
    assert.equal(m.addEntry(m.addEntry([], "a", 1, ""), "b", 5, "").length, 2);
  },
  average: (m) => {
    assert.equal(m.averageMood(E(m)), 3.5);
  },
  average_rounded: (m) => {
    assert.equal(m.averageMood([{ date: "a", mood: 1 }, { date: "b", mood: 2 }, { date: "c", mood: 2 }]), 1.7);
  },
  average_empty: (m) => {
    assert.equal(m.averageMood([]), 0);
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
