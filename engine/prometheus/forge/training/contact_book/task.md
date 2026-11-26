Build a contact book app: `index.html` has inputs `#name`, `#phone` and `#search`, a button `#add` and a list
`#contacts`. In `logic.js` export `addContact(list, name, phone)` (a NEW array; a phone number already in the
list, comparing digits only, or a blank name, returns the list unchanged) and `search(list, query)`: contacts whose
name contains the query ignoring case, or whose phone digits contain the query's digits, sorted by name.

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
