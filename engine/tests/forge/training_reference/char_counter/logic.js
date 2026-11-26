export function countChars(text, limit) {
  const used = text.length;
  return { used, left: Math.max(0, limit - used), over: used > limit };
}
