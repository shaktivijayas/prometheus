Build a pomodoro timer app: `index.html` shows the time left in `#time` and has a `#start` button.
    In `logic.js` export `format(seconds)` returning "MM:SS" (format(1500) is "25:00", format(65) is "01:05") and
    `tick(state)`, where state is `{remaining, running}`: it returns a NEW state with remaining reduced by 1 when
    running and above 0; when remaining reaches 0, running becomes false.

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
