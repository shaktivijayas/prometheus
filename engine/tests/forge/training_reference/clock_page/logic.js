const p = (n) => String(n).padStart(2, "0");
export function formatClock(h, m, s, use24) {
  if (use24) return `${p(h)}:${p(m)}:${p(s)}`;
  const hh = h % 12 === 0 ? 12 : h % 12;
  return `${hh}:${p(m)}:${p(s)} ${h < 12 ? "AM" : "PM"}`;
}
