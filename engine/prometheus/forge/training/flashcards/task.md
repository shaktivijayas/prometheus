Build a flashcards app: `index.html` shows the card in `#card` with buttons `#flip` and `#next`. In `logic.js`
export `start(cards)` returning the state `{cards, index: 0, showBack: false}`, `flip(state)` toggling `showBack`,
`next(state)` moving to the next card (wrapping) with the front showing, and `face(state)` returning the visible
text (`card.front` or `card.back`, "" when there are no cards). Every function returns a NEW state.

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
