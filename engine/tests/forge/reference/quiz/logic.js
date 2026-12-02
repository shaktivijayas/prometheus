export function grade(questions, answers) {
  const norm = (s) => String(s ?? "").toLowerCase();
  const score = questions.filter((q, i) => norm(q.answer) === norm(answers[i])).length;
  return { score, total: questions.length };
}
