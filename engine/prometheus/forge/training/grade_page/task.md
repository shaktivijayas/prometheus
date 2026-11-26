Build a grade calculator page: `index.html` has an input `#scores` (comma-separated numbers) and shows `#average`
and `#letter`. In `logic.js` export `parseScores(text)` (numbers in order, ignoring blanks and anything that is not
a number), `average(scores)` (0 for none) and `letter(avg)`: "A" for 90+, "B" 80+, "C" 70+, "D" 60+, else "F".

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
