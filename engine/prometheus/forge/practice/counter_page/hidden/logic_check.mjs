import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");

const checks = {
  inc: (m) => {
    assert.equal(m.step(0, "inc"), 1);
  },
  inc_any: (m) => {
    assert.equal(m.step(41, "inc"), 42);
  },
  dec: (m) => {
    assert.equal(m.step(5, "dec"), 4);
  },
  dec_to_zero: (m) => {
    assert.equal(m.step(1, "dec"), 0);
  },
  never_below_zero: (m) => {
    assert.equal(m.step(0, "dec"), 0);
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
