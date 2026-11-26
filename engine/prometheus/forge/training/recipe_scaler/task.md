Build a recipe scaler app: `index.html` has an input `#servings` and a list `#ingredients`. In `logic.js` export
`scale(ingredients, fromServings, toServings)` returning a NEW array of `{name, amount, unit}` with each amount
multiplied by toServings / fromServings and rounded to 2 decimals. `fromServings` must be positive: otherwise
throw an Error.

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
