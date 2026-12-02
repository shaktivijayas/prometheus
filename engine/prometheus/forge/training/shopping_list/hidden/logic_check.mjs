import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");
const L = [{ name: "Milk", qty: 3 }, { name: "eggs", qty: 6 }];
const checks = {
  add: (m) => {
    assert.deepEqual(m.addItem([], "Milk", 1), [{ name: "Milk", qty: 1 }]);
  },
  add_same_name_sums: (m) => {
    let l = m.addItem([], "Milk", 1); l = m.addItem(l, "eggs", 6); l = m.addItem(l, "milk", 2); assert.deepEqual(l, L);
  },
  add_new_array: (m) => {
    const a = [{ name: "Milk", qty: 3 }]; const b = m.addItem(a, "tea", 1); assert.notEqual(b, a); assert.equal(a.length, 1);
  },
  merge_leaves_input: (m) => {
    const a = [{ name: "Milk", qty: 3 }]; m.addItem(a, "milk", 2); assert.equal(a[0].qty, 3);
  },
  qty_below_one_ignored: (m) => {
    assert.equal(m.addItem(L, "bread", 0).length, 2);
  },
  total: (m) => {
    assert.equal(m.totalQty(L), 9);
  },
  total_empty: (m) => {
    assert.equal(m.totalQty([]), 0);
  },
  remove_ignoring_case: (m) => {
    assert.deepEqual(m.removeItem(L, "MILK"), [{ name: "eggs", qty: 6 }]);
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
