import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");

const checks = {
  mortgage: (m) => {
    assert.equal(m.monthlyPayment(100000, 6, 30), 599.55);
  },
  short_loan: (m) => {
    assert.equal(m.monthlyPayment(5000, 12, 2), 235.37);
  },
  zero_rate: (m) => {
    assert.equal(m.monthlyPayment(1200, 0, 1), 100);
  },
  zero_rate_rounded: (m) => {
    assert.equal(m.monthlyPayment(1000, 0, 3), 27.78);
  },
  one_year: (m) => {
    assert.equal(m.monthlyPayment(12000, 5, 1), 1027.29);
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
