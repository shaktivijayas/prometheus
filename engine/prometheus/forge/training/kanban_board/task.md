Build a kanban app: `index.html` has three columns `#todo`, `#doing` and `#done`. The board is
`{todo: [...], doing: [...], done: [...]}` of cards `{id, title}`. In `logic.js` export
`addCard(board, title)` (a NEW board with `{id, title}` at the end of todo; id is one more than the largest id on the
board, starting at 1) and `moveCard(board, id, column)` (a NEW board with that card moved to the end of the column;
an unknown id or column returns the board unchanged).

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
