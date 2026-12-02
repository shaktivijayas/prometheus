import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");
const Z = { days: 0, hours: 0, minutes: 0, seconds: 0 };
const checks = {
  all_units: (m) => {
    assert.deepEqual(m.timeLeft(0, ((2 * 24 + 3) * 60 + 4) * 60000 + 5000), { days: 2, hours: 3, minutes: 4, seconds: 5 });
  },
  past_target: (m) => {
    assert.deepEqual(m.timeLeft(10000, 5000), Z);
  },
  exactly_now: (m) => {
    assert.deepEqual(m.timeLeft(5000, 5000), Z);
  },
  whole_seconds: (m) => {
    assert.deepEqual(m.timeLeft(0, 1999), { ...Z, seconds: 1 });
  },
  one_day: (m) => {
    assert.deepEqual(m.timeLeft(0, 86400000), { ...Z, days: 1 });
  },
  offset_now: (m) => {
    assert.deepEqual(m.timeLeft(1000, 1000 + 3600000), { ...Z, hours: 1 });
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
