import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");

const checks = {
  km_to_m: (m) => {
    close(m.convert(1, "km", "m"), 1000);
  },
  m_to_km: (m) => {
    close(m.convert(500, "m", "km"), 0.5);
  },
  mi_to_km: (m) => {
    close(m.convert(1, "mi", "km"), 1.609344);
  },
  km_to_mi: (m) => {
    close(m.convert(1.609344, "km", "mi"), 1);
  },
  mi_to_m: (m) => {
    close(m.convert(2, "mi", "m"), 3218.688);
  },
  m_to_mi: (m) => {
    close(m.convert(1609.344, "m", "mi"), 1);
  },
  same_unit: (m) => {
    close(m.convert(5, "m", "m"), 5);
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
