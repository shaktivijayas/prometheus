import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");
const e = [
  { desc: "pay", amount: 1000, date: "2025-03-01" },
  { desc: "rent", amount: -400, date: "2025-03-02" },
  { desc: "food", amount: -50.5, date: "2025-03-20" },
  { desc: "gift", amount: 20, date: "2025-04-01" },
];
const checks = {
  balance: (m) => {
    close(m.balance(e), 569.5);
  },
  balance_empty: (m) => {
    assert.equal(m.balance([]), 0);
  },
  month_summary: (m) => {
    const s = m.monthSummary(e, "2025-03"); close(s.income, 1000); close(s.spending, 450.5); close(s.net, 549.5);
  },
  spending_is_positive: (m) => {
    assert.ok(m.monthSummary(e, "2025-03").spending > 0);
  },
  other_month: (m) => {
    const s = m.monthSummary(e, "2025-04"); close(s.income, 20); close(s.spending, 0); close(s.net, 20);
  },
  empty_month: (m) => {
    const s = m.monthSummary(e, "2024-01"); assert.ok(s.income === 0 && s.spending === 0 && s.net === 0);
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
