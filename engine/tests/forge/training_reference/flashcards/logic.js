export function start(cards) { return { cards, index: 0, showBack: false }; }
export function flip(state) { return { ...state, showBack: !state.showBack }; }
export function next(state) {
  const n = state.cards.length;
  return { ...state, index: n ? (state.index + 1) % n : 0, showBack: false };
}
export function face(state) {
  const c = state.cards[state.index];
  return c ? (state.showBack ? c.back : c.front) : "";
}
