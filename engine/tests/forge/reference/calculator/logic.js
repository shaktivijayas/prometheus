export function evaluate(expr) {
  const tokens = expr.match(/\d+(?:\.\d+)?|\.\d+|[+\-*/]/g) || [];
  let i = 0;
  const number = () => Number(tokens[i++]);
  const term = () => {
    let v = number();
    while (tokens[i] === "*" || tokens[i] === "/") {
      const op = tokens[i++];
      const r = number();
      v = op === "*" ? v * r : v / r;
    }
    return v;
  };
  let v = term();
  while (tokens[i] === "+" || tokens[i] === "-") {
    const op = tokens[i++];
    const r = term();
    v = op === "+" ? v + r : v - r;
  }
  return v;
}
