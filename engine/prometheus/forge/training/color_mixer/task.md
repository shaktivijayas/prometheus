Build a color mixer page: `index.html` has number inputs `#r`, `#g`, `#b` and a `#swatch` that shows the color.
In `logic.js` export `toHex(r, g, b)` returning "#rrggbb" in lowercase (values rounded and clamped to 0..255)
and `fromHex(hex)` returning `{r, g, b}` (accepts "#rrggbb" or "rrggbb").

Use plain HTML, CSS and JavaScript. Put the logic in `logic.js` as an ES module (`export function ...`) and load it from `index.html` with `<script type="module">`. Keep the element ids exactly as given.
