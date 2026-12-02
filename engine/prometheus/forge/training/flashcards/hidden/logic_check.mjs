import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");
const cards = [{ front: "hola", back: "hello" }, { front: "gato", back: "cat" }];
const checks = {
  start: (m) => {
    assert.deepEqual(m.start(cards), { cards, index: 0, showBack: false });
  },
  front_first: (m) => {
    assert.equal(m.face(m.start(cards)), "hola");
  },
  flip_shows_back: (m) => {
    assert.equal(m.face(m.flip(m.start(cards))), "hello");
  },
  flip_twice: (m) => {
    assert.equal(m.face(m.flip(m.flip(m.start(cards)))), "hola");
  },
  flip_new_state: (m) => {
    const s0 = m.start(cards); const s1 = m.flip(s0); assert.notEqual(s1, s0); assert.equal(s0.showBack, false);
  },
  next_shows_front: (m) => {
    const s = m.next(m.flip(m.start(cards))); assert.deepEqual([s.index, s.showBack, m.face(s)], [1, false, "gato"]);
  },
  next_wraps: (m) => {
    assert.equal(m.next(m.next(m.start(cards))).index, 0);
  },
  no_cards: (m) => {
    assert.equal(m.face(m.start([])), "");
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
