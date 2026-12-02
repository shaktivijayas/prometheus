import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");

const checks = {
  next: (m) => {
    assert.equal(m.nextIndex(0, 3), 1);
  },
  next_wraps: (m) => {
    assert.equal(m.nextIndex(2, 3), 0);
  },
  prev: (m) => {
    assert.equal(m.prevIndex(2, 3), 1);
  },
  prev_wraps: (m) => {
    assert.equal(m.prevIndex(0, 3), 2);
  },
  pick_wraps: (m) => {
    assert.equal(m.pick(["a", "b"], 5), "b");
  },
  pick: (m) => {
    assert.equal(m.pick(["a", "b", "c"], 1), "b");
  },
  pick_empty: (m) => {
    assert.equal(m.pick([], 0), "");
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
