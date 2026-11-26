export function balance(entries) { return entries.reduce((a, e) => a + e.amount, 0); }
export function monthSummary(entries, month) {
  const inMonth = entries.filter((e) => e.date.startsWith(month));
  const income = inMonth.filter((e) => e.amount > 0).reduce((a, e) => a + e.amount, 0);
  const spending = -inMonth.filter((e) => e.amount < 0).reduce((a, e) => a + e.amount, 0);
  return { income, spending, net: income - spending };
}
