import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");
const empty = { todo: [], doing: [], done: [] };
const two = () => m => m.addCard(m.addCard(empty, "write"), "test");
const checks = {
  add: (m) => {
    assert.deepEqual(m.addCard(empty, "write").todo, [{ id: 1, title: "write" }]);
  },
  ids_increase: (m) => {
    assert.deepEqual(two()(m).todo, [{ id: 1, title: "write" }, { id: 2, title: "test" }]);
  },
  add_new_board: (m) => {
    const b = m.addCard(empty, "x"); assert.notEqual(b, empty); assert.equal(empty.todo.length, 0);
  },
  move: (m) => {
    const moved = m.moveCard(two()(m), 1, "doing"); assert.deepEqual(moved.doing, [{ id: 1, title: "write" }]); assert.deepEqual(moved.todo, [{ id: 2, title: "test" }]);
  },
  move_new_board: (m) => {
    const b = two()(m); m.moveCard(b, 1, "doing"); assert.equal(b.todo.length, 2);
  },
  next_id_counts_every_column: (m) => {
    assert.equal(m.addCard(m.moveCard(two()(m), 2, "done"), "ship").todo[1].id, 3);
  },
  move_to_end: (m) => {
    let b = m.moveCard(two()(m), 1, "done"); b = m.moveCard(b, 2, "done"); assert.deepEqual(b.done.map((c) => c.id), [1, 2]);
  },
  unknown_id: (m) => {
    const b = two()(m); assert.deepEqual(m.moveCard(b, 99, "done"), b);
  },
  unknown_column: (m) => {
    const b = two()(m); assert.deepEqual(m.moveCard(b, 1, "archive"), b);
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
