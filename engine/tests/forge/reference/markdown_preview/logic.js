function inline(s) {
  return s
    .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2">$1</a>')
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/\*([^*]+)\*/g, "<em>$1</em>");
}

export function render(md) {
  return md
    .split("\n")
    .filter((line) => line.trim())
    .map((line) => {
      if (line.startsWith("## ")) return `<h2>${inline(line.slice(3))}</h2>`;
      if (line.startsWith("# ")) return `<h1>${inline(line.slice(2))}</h1>`;
      return `<p>${inline(line)}</p>`;
    })
    .join("\n");
}
