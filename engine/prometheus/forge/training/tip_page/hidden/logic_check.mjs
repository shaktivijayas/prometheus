import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");

const checks = {
  twenty_percent: (m) => {
    assert.deepEqual(m.tip(50, 20), { tip: 10, total: 60 });
  },
  rounded_to_cents: (m) => {
    assert.deepEqual(m.tip(33.33, 15), { tip: 5, total: 38.33 });
  },
  zero_bill: (m) => {
    assert.deepEqual(m.tip(0, 10), { tip: 0, total: 0 });
  },
  zero_percent: (m) => {
    assert.deepEqual(m.tip(80, 0), { tip: 0, total: 80 });
  },
  fraction_of_cent: (m) => {
    assert.deepEqual(m.tip(10.1, 10), { tip: 1.01, total: 11.11 });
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
