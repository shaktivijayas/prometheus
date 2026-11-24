export function format(seconds) {
  const m = String(Math.floor(seconds / 60)).padStart(2, "0");
  const s = String(seconds % 60).padStart(2, "0");
  return `${m}:${s}`;
}

export function tick(state) {
  if (!state.running || state.remaining <= 0) return { ...state };
  const remaining = state.remaining - 1;
  return { remaining, running: remaining > 0 };
}
