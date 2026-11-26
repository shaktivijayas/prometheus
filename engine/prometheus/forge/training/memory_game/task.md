Build a memory card game: `index.html` has a `#grid` of cards and shows `#moves`. In `logic.js` export
`makeDeck(symbols, rng)` returning a NEW array with every symbol twice, shuffled with Fisher-Yates from the last
index down, where step i swaps index i with `Math.floor(rng() * (i + 1))`, and `isMatch(deck, a, b)`: true when
positions a and b differ and hold the same symbol.

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
