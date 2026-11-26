export function rollDice(count, sides, rng) {
  return Array.from({ length: count }, () => Math.floor(rng() * sides) + 1);
}
export function sum(rolls) { return rolls.reduce((a, b) => a + b, 0); }
