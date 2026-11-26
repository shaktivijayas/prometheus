Build a stopwatch app: `index.html` shows the time in `#display` with buttons `#start`, `#lap` and `#reset` and
a list `#laps`. In `logic.js` export `formatMs(ms)` returning "MM:SS.cc" (minutes, seconds, hundredths, all
zero-padded; minutes may exceed 59) and `addLap(laps, elapsedMs)` returning a NEW array where each lap is
`{total, split}`: the elapsed time at the lap and the time since the previous lap.

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
