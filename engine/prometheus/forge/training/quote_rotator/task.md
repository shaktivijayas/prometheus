Build a quote page: `index.html` shows a quote in `#quote` with buttons `#prev` and `#next`. In `logic.js` export
`nextIndex(i, n)` and `prevIndex(i, n)` that move through n quotes and wrap around at both ends, and
`pick(quotes, i)` returning the quote at a wrapped index ("" when there are no quotes).

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
