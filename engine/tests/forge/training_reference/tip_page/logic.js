const r2 = (x) => Math.round(x * 100) / 100;
export function tip(bill, percent) {
  const t = r2(bill * percent / 100);
  return { tip: t, total: r2(bill + t) };
}
