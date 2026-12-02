export function addItem(list, text) {
  if (!String(text).trim()) return [...list];
  return [...list, { text, done: false }];
}

export function removeItem(list, i) {
  return list.filter((_, j) => j !== i);
}
