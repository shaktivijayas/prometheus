const digits = (s) => s.replace(/\D/g, "");
export function addContact(list, name, phone) {
  if (!name.trim() || list.some((c) => digits(c.phone) === digits(phone))) return list;
  return [...list, { name: name.trim(), phone }];
}
export function search(list, query) {
  const q = query.toLowerCase();
  const qd = digits(query);
  return list
    .filter((c) => c.name.toLowerCase().includes(q) || (qd && digits(c.phone).includes(qd)))
    .sort((a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: "base" }));
}
