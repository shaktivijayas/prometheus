export function step(n, op) {
  return op === "inc" ? n + 1 : Math.max(0, n - 1);
}
