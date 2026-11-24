Build a to-do web page: `index.html` has a text input `#new`, a button `#add` and a list `#list`.
    In `logic.js` export `addItem(list, text)` (returns a NEW array with `{text, done: false}` appended; blank text
    is ignored) and `removeItem(list, i)` (returns a NEW array without item i).

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
