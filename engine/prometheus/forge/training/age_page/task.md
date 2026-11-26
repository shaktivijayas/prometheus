Build an age calculator page: `index.html` has a date input `#birth` and shows the age in `#age`. In `logic.js`
export `ageOn(birth, today)` taking ISO dates ("YYYY-MM-DD") and returning whole years completed (the birthday
counts on the day itself), or -1 if `birth` is after `today`.

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
