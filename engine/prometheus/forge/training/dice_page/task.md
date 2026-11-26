Build a dice roller page: `index.html` has an input `#count`, a button `#roll` and shows results in `#result`.
In `logic.js` export `rollDice(count, sides, rng)` returning an array of `count` rolls from 1 to `sides`, where
`rng()` returns a number in [0, 1) (each roll is `Math.floor(rng() * sides) + 1`), and `sum(rolls)`.

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
