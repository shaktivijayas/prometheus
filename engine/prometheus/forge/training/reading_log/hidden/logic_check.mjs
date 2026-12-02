import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");
let B = m => { let b = m.addBook([], "Dune", 412); b = m.addBook(b, "Emma", 474); return m.addBook(b, "Short", 474); };
const checks = {
  add: (m) => {
    assert.equal(m.addBook([], "Dune", 412).length, 1);
  },
  add_new_array: (m) => {
    const a = []; const b = m.addBook(a, "Dune", 412); assert.notEqual(b, a); assert.equal(a.length, 0);
  },
  blank_title_ignored: (m) => {
    assert.equal(m.addBook(B(m), "", 10).length, 3);
  },
  fraction_pages_ignored: (m) => {
    assert.equal(m.addBook(B(m), "Bad", 2.5).length, 3);
  },
  negative_pages_ignored: (m) => {
    assert.equal(m.addBook(B(m), "Bad", -1).length, 3);
  },
  zero_pages_ignored: (m) => {
    assert.equal(m.addBook(B(m), "Bad", 0).length, 3);
  },
  total: (m) => {
    assert.equal(m.totalPages(B(m)), 1360);
  },
  longest_first_on_tie: (m) => {
    assert.equal(m.longest(B(m)), "Emma");
  },
  longest_empty: (m) => {
    assert.equal(m.longest([]), null);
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
