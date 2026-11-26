export function parseScores(text) {
  return text.split(",").map((s) => s.trim()).filter((s) => s !== "" && !isNaN(Number(s))).map(Number);
}
export function average(scores) {
  return scores.length ? scores.reduce((a, b) => a + b, 0) / scores.length : 0;
}
export function letter(avg) {
  return avg >= 90 ? "A" : avg >= 80 ? "B" : avg >= 70 ? "C" : avg >= 60 ? "D" : "F";
}
