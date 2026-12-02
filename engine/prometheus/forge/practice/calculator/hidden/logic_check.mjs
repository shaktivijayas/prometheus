import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");

const checks = {
  precedence: (m) => {
    assert.equal(m.evaluate("2+3*4"), 14);
  },
  precedence_mixed: (m) => {
    assert.equal(m.evaluate("1+2*3-4/2"), 5);
  },
  division: (m) => {
    assert.equal(m.evaluate("10/4"), 2.5);
  },
  subtraction_left_to_right: (m) => {
    assert.equal(m.evaluate("7-2-1"), 4);
  },
  division_left_to_right: (m) => {
    assert.equal(m.evaluate("8/2/2"), 2);
  },
  decimals: (m) => {
    assert.equal(m.evaluate("1.5*2"), 3);
  },
  decimal_sum: (m) => {
    close(m.evaluate("0.1+0.2"), 0.3);
  },
  no_eval: (m) => {
    const src = source(); assert.ok(!/\beval\s*\(/.test(src) && !/Function\s*\(/.test(src), "must not use eval or Function");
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
