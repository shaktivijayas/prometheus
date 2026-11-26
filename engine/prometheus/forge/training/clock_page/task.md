Build a clock page: `index.html` shows the time in `#clock` and has a checkbox `#mode24`. In `logic.js` export
`formatClock(h, m, s, use24)`: "HH:MM:SS" when `use24` is true, otherwise "h:MM:SS AM/PM" (12-hour, no leading
zero on the hour, midnight is 12 AM, noon is 12 PM).

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
