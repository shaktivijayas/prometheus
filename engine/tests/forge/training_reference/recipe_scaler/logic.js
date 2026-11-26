export function scale(ingredients, fromServings, toServings) {
  if (!(fromServings > 0)) throw new Error("fromServings must be positive");
  const f = toServings / fromServings;
  return ingredients.map((i) => ({ ...i, amount: Math.round(i.amount * f * 100) / 100 }));
}
