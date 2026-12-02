const M = { m: 1, km: 1000, mi: 1609.344 };

export function convert(v, from, to) {
  return (v * M[from]) / M[to];
}
