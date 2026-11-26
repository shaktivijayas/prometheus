Build a loan calculator page: `index.html` has inputs `#amount`, `#rate` (yearly percent) and `#years`, and shows
`#payment`. In `logic.js` export `monthlyPayment(principal, ratePercent, years)`: the standard amortised monthly
payment rounded to 2 decimals (principal divided by the number of months when the rate is 0).

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
