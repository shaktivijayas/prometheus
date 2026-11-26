const p = (n) => String(n).padStart(2, "0");
export function formatMs(ms) {
  const cs = Math.floor(ms / 10);
  const minutes = Math.floor(cs / 6000);
  const seconds = Math.floor((cs % 6000) / 100);
  return `${p(minutes)}:${p(seconds)}.${p(cs % 100)}`;
}
export function addLap(laps, elapsedMs) {
  const prev = laps.length ? laps[laps.length - 1].total : 0;
  return [...laps, { total: elapsedMs, split: elapsedMs - prev }];
}
