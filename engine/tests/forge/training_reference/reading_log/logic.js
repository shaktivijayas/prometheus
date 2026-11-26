export function addBook(books, title, pages) {
  if (!title.trim() || !Number.isInteger(pages) || pages <= 0) return books;
  return [...books, { title: title.trim(), pages }];
}
export function totalPages(books) { return books.reduce((a, b) => a + b.pages, 0); }
export function longest(books) {
  let best = null;
  for (const b of books) if (!best || b.pages > best.pages) best = b;
  return best ? best.title : null;
}
