const words = (t) => (t.match(/[A-Za-z0-9]+/g) || []).map((w) => w.toLowerCase());
const cap = (w) => w.charAt(0).toUpperCase() + w.slice(1);
export function toCase(text, mode) {
  const w = words(text);
  if (mode === "camel") return w.map((x, i) => (i ? cap(x) : x)).join("");
  if (mode === "snake") return w.join("_");
  if (mode === "kebab") return w.join("-");
  return w.map(cap).join(" ");
}
