Build a character counter page: `index.html` has a textarea `#text` and shows the count in `#count`. In
`logic.js` export `countChars(text, limit)` returning `{used, left, over}`: characters used, how many remain
(never below 0), and whether the text is over the limit.

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
