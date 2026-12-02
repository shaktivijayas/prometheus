import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");

const checks = {
  under_limit: (m) => {
    assert.deepEqual(m.countChars("hello", 10), { used: 5, left: 5, over: false });
  },
  over_limit: (m) => {
    assert.deepEqual(m.countChars("hello world", 5), { used: 11, left: 0, over: true });
  },
  empty: (m) => {
    assert.deepEqual(m.countChars("", 3), { used: 0, left: 3, over: false });
  },
  exactly_at_limit: (m) => {
    assert.deepEqual(m.countChars("abc", 3), { used: 3, left: 0, over: false });
  },
  spaces_count: (m) => {
    assert.equal(m.countChars("a b", 10).used, 3);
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
