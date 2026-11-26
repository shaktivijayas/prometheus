export function addEntry(entries, date, mood, note) {
  if (!(mood >= 1 && mood <= 5)) return entries;
  const rest = entries.filter((x) => x.date !== date);
  return [...rest, { date, mood, note }].sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0));
}
export function averageMood(entries) {
  if (!entries.length) return 0;
  return Math.round((entries.reduce((a, x) => a + x.mood, 0) / entries.length) * 10) / 10;
}
