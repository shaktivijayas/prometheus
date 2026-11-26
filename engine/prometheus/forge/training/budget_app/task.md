Build a budget app: `index.html` has inputs `#desc`, `#amount` and `#date`, a button `#add` and shows `#balance`.
Entries are `{desc, amount, date}` with positive amounts for income and negative for spending. In `logic.js`
export `balance(entries)` and `monthSummary(entries, month)` (month is "YYYY-MM") returning
`{income, spending, net}` for entries in that month, where spending is a positive number.

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
