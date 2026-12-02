import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");

const checks = {
  to_hex: (m) => {
    assert.equal(m.toHex(255, 0, 128), "#ff0080");
  },
  to_hex_clamps_and_rounds: (m) => {
    assert.equal(m.toHex(300, -5, 15.6), "#ff0010");
  },
  to_hex_pads: (m) => {
    assert.equal(m.toHex(1, 2, 3), "#010203");
  },
  from_hex_any_case: (m) => {
    assert.deepEqual(m.fromHex("#1a2B3c"), { r: 26, g: 43, b: 60 });
  },
  from_hex_no_hash: (m) => {
    assert.deepEqual(m.fromHex("000000"), { r: 0, g: 0, b: 0 });
  },
  round_trip: (m) => {
    const c = m.fromHex("#c0ffee"); assert.equal(m.toHex(c.r, c.g, c.b), "#c0ffee");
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
