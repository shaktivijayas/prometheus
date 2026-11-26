Build a text case converter page: `index.html` has an input `#input`, a select `#mode` and shows `#output`. In
`logic.js` export `toCase(text, mode)` for modes "camel" (helloWorld), "snake" (hello_world), "kebab"
(hello-world) and "title" (Hello World). Words are runs of letters and digits; anything else separates words.

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
