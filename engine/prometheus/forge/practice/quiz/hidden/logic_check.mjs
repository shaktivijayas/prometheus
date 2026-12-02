import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");
const qs = [{ text: "a?", options: ["x", "y"], answer: "x" }, { text: "b?", options: ["x", "y"], answer: "Y" }];
const checks = {
  all_right: (m) => {
    assert.deepEqual(m.grade(qs, ["x", "Y"]), { score: 2, total: 2 });
  },
  one_wrong: (m) => {
    assert.deepEqual(m.grade(qs, ["y", "y"]), { score: 1, total: 2 });
  },
  ignores_case: (m) => {
    assert.deepEqual(m.grade(qs, ["X", "y"]), { score: 2, total: 2 });
  },
  all_wrong: (m) => {
    assert.deepEqual(m.grade(qs, ["y", "x"]), { score: 0, total: 2 });
  },
  total_is_question_count: (m) => {
    const three = [...qs, { text: "c?", options: ["p", "q"], answer: "q" }]; assert.deepEqual(m.grade(three, ["x", "y", "q"]), { score: 3, total: 3 });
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
