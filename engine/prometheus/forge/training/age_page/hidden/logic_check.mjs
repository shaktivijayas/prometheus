import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");

const checks = {
  day_before_birthday: (m) => {
    assert.equal(m.ageOn("2000-05-20", "2025-05-19"), 24);
  },
  on_birthday: (m) => {
    assert.equal(m.ageOn("2000-05-20", "2025-05-20"), 25);
  },
  leap_day: (m) => {
    assert.equal(m.ageOn("2000-02-29", "2001-03-01"), 1);
  },
  born_today: (m) => {
    assert.equal(m.ageOn("2025-01-01", "2025-01-01"), 0);
  },
  earlier_month: (m) => {
    assert.equal(m.ageOn("1990-12-31", "2025-06-15"), 34);
  },
  future_birth: (m) => {
    assert.equal(m.ageOn("2030-01-01", "2025-01-01"), -1);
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
