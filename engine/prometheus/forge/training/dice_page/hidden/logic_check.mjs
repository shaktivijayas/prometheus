import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");
const seq = [0, 0.5, 0.999];
const seqRng = () => { let i = 0; return () => seq[i++ % seq.length]; };
const checks = {
  rolls_from_rng: (m) => {
    assert.deepEqual(m.rollDice(3, 6, seqRng()), [1, 4, 6]);
  },
  count: (m) => {
    assert.equal(m.rollDice(5, 20, Math.random).length, 5);
  },
  in_range: (m) => {
    assert.ok(m.rollDice(200, 4, Math.random).every((x) => Number.isInteger(x) && x >= 1 && x <= 4));
  },
  zero_dice: (m) => {
    assert.equal(m.rollDice(0, 6, seqRng()).length, 0);
  },
  sum: (m) => {
    assert.equal(m.sum([1, 4, 6]), 11);
  },
  sum_empty: (m) => {
    assert.equal(m.sum([]), 0);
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
