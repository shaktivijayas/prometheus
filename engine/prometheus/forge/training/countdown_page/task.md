Build a countdown page: `index.html` has a datetime input `#target` and shows the time left in `#left`. In
`logic.js` export `timeLeft(nowMs, targetMs)` returning `{days, hours, minutes, seconds}` of whole units left
(all zeros once the target has passed).

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
