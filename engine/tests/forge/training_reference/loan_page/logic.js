export function monthlyPayment(principal, ratePercent, years) {
  const n = years * 12;
  const r = ratePercent / 100 / 12;
  const p = r === 0 ? principal / n : (principal * r) / (1 - Math.pow(1 + r, -n));
  return Math.round(p * 100) / 100;
}
