import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");

const checks = {
  empty: (m) => {
    assert.equal(m.strength(""), 0);
  },
  length_only: (m) => {
    assert.equal(m.strength("abcdefgh"), 1);
  },
  mixed_case: (m) => {
    assert.equal(m.strength("Abcdefgh"), 2);
  },
  digit: (m) => {
    assert.equal(m.strength("Abcdefg1"), 3);
  },
  all_four: (m) => {
    assert.equal(m.strength("Abcdef1!"), 4);
  },
  short_but_varied: (m) => {
    assert.equal(m.strength("A1!"), 2);
  },
  one_case_is_not_enough: (m) => {
    assert.equal(m.strength("ABCDEFG1"), 2);
  },
  space_is_a_symbol: (m) => {
    assert.equal(m.strength("a b"), 1);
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
