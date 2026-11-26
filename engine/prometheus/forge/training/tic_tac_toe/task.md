Build a tic-tac-toe app: `index.html` has a `#board` of nine cells and shows `#status`. The board is an array of
9 values, each "X", "O" or "". In `logic.js` export `winner(board)` returning "X" or "O" for three in a row,
"draw" for a full board with no winner, or null while the game is on, and `nextPlayer(board)`: "X" moves first,
then they alternate.

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
