Build an expense tracker app: `index.html` has an input `#amount`, a category input or select `#category`, and
    a list of expenses. In `logic.js` export `total(items)` (the sum of item.amount) and `byCategory(items)` (an
    object mapping each category to its total). Items look like `{amount, category}`.

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
