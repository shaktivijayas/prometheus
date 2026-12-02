import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");
const ing = [{ name: "flour", amount: 200, unit: "g" }, { name: "egg", amount: 3, unit: "" }];
const checks = {
  scale_up: (m) => {
    assert.deepEqual(m.scale(ing, 4, 6), [{ name: "flour", amount: 300, unit: "g" }, { name: "egg", amount: 4.5, unit: "" }]);
  },
  scale_down: (m) => {
    assert.deepEqual(m.scale(ing, 3, 1)[1], { name: "egg", amount: 1, unit: "" });
  },
  rounded: (m) => {
    assert.equal(m.scale([{ name: "salt", amount: 1, unit: "tsp" }], 3, 1)[0].amount, 0.33);
  },
  same_servings: (m) => {
    assert.deepEqual(m.scale(ing, 4, 4), ing);
  },
  input_untouched: (m) => {
    const copy = JSON.parse(JSON.stringify(ing)); m.scale(ing, 4, 8); assert.deepEqual(ing, copy);
  },
  zero_from_throws: (m) => {
    assert.throws(() => m.scale(ing, 0, 2));
  },
  negative_from_throws: (m) => {
    assert.throws(() => m.scale(ing, -2, 2));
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
