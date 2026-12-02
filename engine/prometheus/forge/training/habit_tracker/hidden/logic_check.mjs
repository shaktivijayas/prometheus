import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");
const A = [{ name: "Read", days: [] }];
const checks = {
  add: (m) => {
    assert.deepEqual(m.addHabit([], "Read"), [{ name: "Read", days: [] }]);
  },
  add_new_array: (m) => {
    const a = []; const b = m.addHabit(a, "Run"); assert.notEqual(b, a); assert.equal(a.length, 0);
  },
  duplicate_ignoring_case: (m) => {
    assert.equal(m.addHabit(A, "read").length, 1);
  },
  blank_ignored: (m) => {
    assert.equal(m.addHabit(A, "  ").length, 1);
  },
  mark_day_once: (m) => {
    const b = m.markDay(m.markDay(A, "Read", "2025-01-02"), "Read", "2025-01-02"); assert.deepEqual(b[0].days, ["2025-01-02"]);
  },
  mark_day_new_array: (m) => {
    const a = [{ name: "Read", days: [] }]; m.markDay(a, "Read", "2025-01-02"); assert.deepEqual(a[0].days, []);
  },
  streak: (m) => {
    assert.equal(m.streak(["2025-01-01", "2025-01-02", "2025-01-03"], "2025-01-03"), 3);
  },
  streak_broken: (m) => {
    assert.equal(m.streak(["2025-01-01", "2025-01-03"], "2025-01-03"), 1);
  },
  streak_across_months: (m) => {
    assert.equal(m.streak(["2025-01-31", "2025-02-01"], "2025-02-01"), 2);
  },
  streak_empty: (m) => {
    assert.equal(m.streak([], "2025-01-03"), 0);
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
