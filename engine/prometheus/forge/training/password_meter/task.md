Build a password strength page: `index.html` has an input `#password` and shows the strength in `#meter`. In
`logic.js` export `strength(pw)` returning 0..4: one point each for length of at least 8, a lowercase and an
uppercase letter (one point for having both), a digit, and a symbol (anything that is not a letter or digit).

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
