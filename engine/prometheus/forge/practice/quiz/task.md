Build a quiz app: `index.html` shows the current question in `#question` with answer buttons.
    In `logic.js` export `grade(questions, answers)`: questions is a list of `{text, options, answer}`, answers is a
    list of chosen answers; it returns `{score, total}`, comparing answers without regard to case.

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
