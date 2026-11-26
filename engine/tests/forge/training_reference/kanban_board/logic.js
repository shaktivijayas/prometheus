const COLS = ["todo", "doing", "done"];
export function addCard(board, title) {
  const ids = COLS.flatMap((c) => board[c].map((x) => x.id));
  const id = ids.length ? Math.max(...ids) + 1 : 1;
  return { ...board, todo: [...board.todo, { id, title }] };
}
export function moveCard(board, id, column) {
  if (!COLS.includes(column)) return board;
  const card = COLS.flatMap((c) => board[c]).find((x) => x.id === id);
  if (!card) return board;
  const out = {};
  for (const c of COLS) out[c] = board[c].filter((x) => x.id !== id);
  out[column] = [...out[column], card];
  return out;
}
