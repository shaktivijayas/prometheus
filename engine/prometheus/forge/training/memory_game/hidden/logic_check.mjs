import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");
const zero = () => 0;
const checks = {
  fisher_yates: (m) => {
    assert.deepEqual(m.makeDeck(["A", "B"], zero), ["B", "A", "B", "A"]);
  },
  every_symbol_twice: (m) => {
    const d = m.makeDeck(["x", "y", "z"], Math.random); assert.deepEqual([...d].sort(), ["x", "x", "y", "y", "z", "z"]);
  },
  input_untouched: (m) => {
    const s = ["A", "B"]; m.makeDeck(s, Math.random); assert.deepEqual(s, ["A", "B"]);
  },
  empty: (m) => {
    assert.deepEqual(m.makeDeck([], zero), []);
  },
  match: (m) => {
    assert.equal(m.isMatch(["A", "B", "A", "B"], 0, 2), true);
  },
  no_match: (m) => {
    assert.equal(m.isMatch(["A", "B", "A", "B"], 0, 1), false);
  },
  same_position: (m) => {
    assert.equal(m.isMatch(["A", "B", "A", "B"], 0, 0), false);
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
