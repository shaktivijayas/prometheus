import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const dir = mkdtempSync(join(tmpdir(), "logic-"));
const copy = join(dir, "logic.mjs");
copyFileSync(join(process.argv[2], "logic.js"), copy);
const m = await import(pathToFileURL(copy).href);
const e = [
  { desc: "pay", amount: 1000, date: "2025-03-01" },
  { desc: "rent", amount: -400, date: "2025-03-02" },
  { desc: "food", amount: -50.5, date: "2025-03-20" },
  { desc: "gift", amount: 20, date: "2025-04-01" },
];
assert.equal(m.balance(e), 569.5);
assert.deepEqual(m.monthSummary(e, "2025-03"), { income: 1000, spending: 450.5, net: 549.5 });
const none = m.monthSummary(e, "2024-01");
assert.ok(none.income === 0 && none.spending === 0 && none.net === 0);  // -0 is fine
console.log("ok");
