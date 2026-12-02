import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");

const checks = {
  camel: (m) => {
    assert.equal(m.toCase("hello world", "camel"), "helloWorld");
  },
  snake: (m) => {
    assert.equal(m.toCase("Hello, big World!", "snake"), "hello_big_world");
  },
  kebab: (m) => {
    assert.equal(m.toCase("make-it_KEBAB", "kebab"), "make-it-kebab");
  },
  title: (m) => {
    assert.equal(m.toCase("the quick fox", "title"), "The Quick Fox");
  },
  camel_lowers_rest: (m) => {
    assert.equal(m.toCase("HELLO big WORLD", "camel"), "helloBigWorld");
  },
  digits_are_word_chars: (m) => {
    assert.equal(m.toCase("route 66 now", "snake"), "route_66_now");
  },
  empty: (m) => {
    assert.equal(m.toCase("", "camel"), "");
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
