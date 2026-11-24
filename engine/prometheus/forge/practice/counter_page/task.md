Build a counter web page: `index.html` shows the number in `#count` with buttons `#inc` and `#dec`.
    In `logic.js` export `step(n, op)`: returns n + 1 for op "inc" and n - 1 for op "dec", never below 0.

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
