Build a habit tracker app: `index.html` has an input `#habit`, a button `#add` and a list `#habits`. In
`logic.js` export `addHabit(habits, name)` (returns a NEW array with `{name, days: []}` appended; a blank name or a
name already present, ignoring case, returns the array unchanged), `markDay(habits, name, day)` (returns a new
array where that habit's `days` includes the ISO date `day` once) and `streak(days, today)`: consecutive days
ending at `today` that are in `days`.

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
