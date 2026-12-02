import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");

const checks = {
  parse_skips_junk: (m) => {
    assert.deepEqual(m.parseScores("90, 80,abc,, 70.5"), [90, 80, 70.5]);
  },
  parse_empty: (m) => {
    assert.deepEqual(m.parseScores(""), []);
  },
  average: (m) => {
    assert.equal(m.average([90, 80, 70]), 80);
  },
  average_empty: (m) => {
    assert.equal(m.average([]), 0);
  },
  letter_a_at_90: (m) => {
    assert.equal(m.letter(90), "A");
  },
  letter_b_below_90: (m) => {
    assert.equal(m.letter(89.9), "B");
  },
  letter_c_and_d: (m) => {
    assert.equal(m.letter(70), "C"); assert.equal(m.letter(60), "D");
  },
  letter_f: (m) => {
    assert.equal(m.letter(59), "F");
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
