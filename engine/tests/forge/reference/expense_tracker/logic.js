export function total(items) {
  return items.reduce((s, it) => s + it.amount, 0);
}

export function byCategory(items) {
  const out = {};
  for (const it of items) out[it.category] = (out[it.category] || 0) + it.amount;
  return out;
}
