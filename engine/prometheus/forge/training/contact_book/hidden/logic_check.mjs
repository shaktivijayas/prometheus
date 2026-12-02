import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");
const L = (m) => m.addContact(m.addContact([], "Zoe", "555-0101"), "adam", "(555) 0199");
const checks = {
  add: (m) => {
    assert.equal(m.addContact([], "Zoe", "555-0101").length, 1);
  },
  add_new_array: (m) => {
    const a = []; const b = m.addContact(a, "Zoe", "1"); assert.notEqual(b, a); assert.equal(a.length, 0);
  },
  same_digits_ignored: (m) => {
    assert.equal(m.addContact(L(m), "Copy", "5550101").length, 2);
  },
  blank_name_ignored: (m) => {
    assert.equal(m.addContact(L(m), " ", "123").length, 2);
  },
  search_name: (m) => {
    assert.deepEqual(m.search(L(m), "o").map((c) => c.name), ["Zoe"]);
  },
  search_name_ignores_case: (m) => {
    assert.deepEqual(m.search(L(m), "ZO").map((c) => c.name), ["Zoe"]);
  },
  search_digits_sorted_by_name: (m) => {
    assert.deepEqual(m.search(L(m), "555").map((c) => c.name), ["adam", "Zoe"]);
  },
  search_digits: (m) => {
    assert.deepEqual(m.search(L(m), "0199").map((c) => c.name), ["adam"]);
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
