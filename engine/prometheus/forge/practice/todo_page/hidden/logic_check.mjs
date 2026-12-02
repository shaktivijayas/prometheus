import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");
const X = { text: "x", done: false }, Y = { text: "y", done: false };
const checks = {
  add_to_empty: (m) => {
    assert.deepEqual(m.addItem([], "milk"), [{ text: "milk", done: false }]);
  },
  add_at_end: (m) => {
    assert.deepEqual(m.addItem([X], "y"), [X, Y]);
  },
  add_returns_new_array: (m) => {
    const a = [X]; const b = m.addItem(a, "y"); assert.notEqual(b, a); assert.deepEqual(a, [X]);
  },
  blank_ignored: (m) => {
    assert.deepEqual(m.addItem([X], "   "), [X]);
  },
  empty_ignored: (m) => {
    assert.deepEqual(m.addItem([X], ""), [X]);
  },
  remove_first: (m) => {
    assert.deepEqual(m.removeItem([X, Y], 0), [Y]);
  },
  remove_last: (m) => {
    assert.deepEqual(m.removeItem([X, Y], 1), [X]);
  },
  remove_returns_new_array: (m) => {
    const a = [X, Y]; const b = m.removeItem(a, 0); assert.notEqual(b, a); assert.deepEqual(a, [X, Y]);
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
