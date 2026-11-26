Build a reading log app: `index.html` has inputs `#title` and `#pages`, a button `#add` and shows `#total`. In
`logic.js` export `addBook(books, title, pages)` (returns a NEW array; a blank title or pages that are not a
positive whole number are ignored), `totalPages(books)` and `longest(books)` (the title with the most pages, the
first one on a tie, null when empty).

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
