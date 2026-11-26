Build a shopping list app: `index.html` has inputs `#item` and `#qty`, a button `#add` and a list `#list`. In
`logic.js` export `addItem(list, name, qty)` (returns a NEW array; adding a name already in the list, ignoring case,
adds to its qty instead; qty below 1 is ignored), `removeItem(list, name)` and `totalQty(list)`.

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
