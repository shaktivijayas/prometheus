const same = (a, b) => a.toLowerCase() === b.toLowerCase();
export function addItem(list, name, qty) {
  if (qty < 1) return list;
  if (list.some((i) => same(i.name, name))) {
    return list.map((i) => (same(i.name, name) ? { ...i, qty: i.qty + qty } : i));
  }
  return [...list, { name, qty }];
}
export function removeItem(list, name) { return list.filter((i) => !same(i.name, name)); }
export function totalQty(list) { return list.reduce((a, i) => a + i.qty, 0); }
