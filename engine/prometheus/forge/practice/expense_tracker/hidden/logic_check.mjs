import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");
const items = [{ amount: 5, category: "food" }, { amount: 2.5, category: "food" }, { amount: 10, category: "bus" }];
const checks = {
  total: (m) => {
    close(m.total(items), 17.5);
  },
  total_empty: (m) => {
    assert.equal(m.total([]), 0);
  },
  total_decimals: (m) => {
    close(m.total([{ amount: 1.25, category: "a" }, { amount: 2.5, category: "b" }]), 3.75);
  },
  by_category: (m) => {
    assert.deepEqual(m.byCategory(items), { food: 7.5, bus: 10 });
  },
  by_category_empty: (m) => {
    assert.deepEqual(m.byCategory([]), {});
  },
  by_category_one: (m) => {
    assert.deepEqual(m.byCategory([{ amount: 3, category: "tea" }]), { tea: 3 });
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
