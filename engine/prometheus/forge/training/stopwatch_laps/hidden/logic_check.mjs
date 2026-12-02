import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");

const checks = {
  format_zero: (m) => {
    assert.equal(m.formatMs(0), "00:00.00");
  },
  format: (m) => {
    assert.equal(m.formatMs(61234), "01:01.23");
  },
  format_over_59_minutes: (m) => {
    assert.equal(m.formatMs(3600000), "60:00.00");
  },
  format_hundredths_pad: (m) => {
    assert.equal(m.formatMs(5070), "00:05.07");
  },
  first_lap: (m) => {
    assert.deepEqual(m.addLap([], 1500), [{ total: 1500, split: 1500 }]);
  },
  split_since_last: (m) => {
    assert.deepEqual(m.addLap(m.addLap([], 1500), 4000), [{ total: 1500, split: 1500 }, { total: 4000, split: 2500 }]);
  },
  lap_new_array: (m) => {
    const a = []; const b = m.addLap(a, 10); assert.notEqual(b, a); assert.equal(a.length, 0);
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
