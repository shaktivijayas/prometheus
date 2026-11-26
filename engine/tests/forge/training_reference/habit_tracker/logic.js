export function addHabit(habits, name) {
  const n = name.trim();
  if (!n || habits.some((h) => h.name.toLowerCase() === n.toLowerCase())) return habits;
  return [...habits, { name: n, days: [] }];
}
export function markDay(habits, name, day) {
  return habits.map((h) => (h.name === name && !h.days.includes(day) ? { ...h, days: [...h.days, day] } : h));
}
export function streak(days, today) {
  const set = new Set(days);
  let n = 0;
  const d = new Date(today + "T00:00:00Z");
  while (set.has(d.toISOString().slice(0, 10))) {
    n++;
    d.setUTCDate(d.getUTCDate() - 1);
  }
  return n;
}
