export function nextIndex(i, n) { return (i + 1) % n; }
export function prevIndex(i, n) { return (i - 1 + n) % n; }
export function pick(quotes, i) {
  if (!quotes.length) return "";
  return quotes[((i % quotes.length) + quotes.length) % quotes.length];
}
