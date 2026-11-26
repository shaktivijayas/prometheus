Build a mood journal app: `index.html` has a select `#mood` (1 to 5), a textarea `#note`, a button `#save` and a
list `#history`. In `logic.js` export `addEntry(entries, date, mood, note)` (a NEW array sorted by date; a second
entry for the same date replaces the first; a mood outside 1..5 is ignored) and `averageMood(entries)` rounded to
1 decimal (0 when empty).

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
