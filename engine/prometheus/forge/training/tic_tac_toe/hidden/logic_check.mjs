import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { copyFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import assert from "node:assert/strict";
const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const source = () => readFileSync(join(process.argv[2], "logic.js"), "utf8");

const checks = {
  row: (m) => {
    assert.equal(m.winner(["X", "X", "X", "", "O", "O", "", "", ""]), "X");
  },
  diagonal: (m) => {
    assert.equal(m.winner(["O", "X", "X", "", "O", "X", "", "", "O"]), "O");
  },
  column: (m) => {
    assert.equal(m.winner(["X", "O", "", "X", "O", "", "", "O", "X"]), "O");
  },
  anti_diagonal: (m) => {
    assert.equal(m.winner(["O", "O", "X", "", "X", "", "X", "", ""]), "X");
  },
  draw: (m) => {
    assert.equal(m.winner(["X", "O", "X", "X", "O", "O", "O", "X", "X"]), "draw");
  },
  win_on_full_board: (m) => {
    assert.equal(m.winner(["X", "O", "X", "O", "X", "O", "O", "X", "X"]), "X");
  },
  game_on: (m) => {
    assert.equal(m.winner(["", "", "", "", "", "", "", "", ""]), null);
  },
  x_first: (m) => {
    assert.equal(m.nextPlayer(["", "", "", "", "", "", "", "", ""]), "X");
  },
  alternate: (m) => {
    assert.equal(m.nextPlayer(["X", "", "", "", "", "", "", "", ""]), "O"); assert.equal(m.nextPlayer(["X", "O", "", "", "", "", "", "", ""]), "X");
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
