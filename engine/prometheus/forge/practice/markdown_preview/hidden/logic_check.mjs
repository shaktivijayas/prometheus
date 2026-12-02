import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");

const checks = {
  h1: (m) => {
    assert.equal(m.render("# Title"), "<h1>Title</h1>");
  },
  h2: (m) => {
    assert.equal(m.render("## Sub"), "<h2>Sub</h2>");
  },
  paragraph: (m) => {
    assert.equal(m.render("hello"), "<p>hello</p>");
  },
  bold_and_italic: (m) => {
    assert.equal(m.render("a **b** *c*"), "<p>a <strong>b</strong> <em>c</em></p>");
  },
  link: (m) => {
    assert.equal(m.render("[x](http://y.z)"), '<p><a href="http://y.z">x</a></p>');
  },
  link_inside_text: (m) => {
    assert.equal(m.render("see [x](http://y.z) now"), '<p>see <a href="http://y.z">x</a> now</p>');
  },
  bold_in_heading: (m) => {
    assert.equal(m.render("# **A**"), "<h1><strong>A</strong></h1>");
  },
  skips_empty_lines: (m) => {
    assert.equal(m.render("# A\n\ntext"), "<h1>A</h1>\n<p>text</p>");
  },
  joins_lines: (m) => {
    assert.equal(m.render("a\nb"), "<p>a</p>\n<p>b</p>");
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
