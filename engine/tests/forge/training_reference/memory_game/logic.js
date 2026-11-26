export function makeDeck(symbols, rng) {
  const deck = [...symbols, ...symbols];
  for (let i = deck.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [deck[i], deck[j]] = [deck[j], deck[i]];
  }
  return deck;
}
export function isMatch(deck, a, b) { return a !== b && deck[a] === deck[b]; }
