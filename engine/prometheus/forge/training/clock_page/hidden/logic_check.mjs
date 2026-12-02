import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");

const checks = {
  hour_24: (m) => {
    assert.equal(m.formatClock(13, 5, 9, true), "13:05:09");
  },
  hour_24_pads: (m) => {
    assert.equal(m.formatClock(7, 0, 0, true), "07:00:00");
  },
  hour_12_pm: (m) => {
    assert.equal(m.formatClock(13, 5, 9, false), "1:05:09 PM");
  },
  midnight: (m) => {
    assert.equal(m.formatClock(0, 0, 0, false), "12:00:00 AM");
  },
  noon: (m) => {
    assert.equal(m.formatClock(12, 30, 0, false), "12:30:00 PM");
  },
  morning: (m) => {
    assert.equal(m.formatClock(9, 15, 30, false), "9:15:30 AM");
  },
  late_evening: (m) => {
    assert.equal(m.formatClock(23, 59, 59, false), "11:59:59 PM");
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
