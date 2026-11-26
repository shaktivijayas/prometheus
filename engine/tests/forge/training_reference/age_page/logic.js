export function ageOn(birth, today) {
  const [by, bm, bd] = birth.split("-").map(Number);
  const [ty, tm, td] = today.split("-").map(Number);
  if (birth > today) return -1;
  let age = ty - by;
  if (tm < bm || (tm === bm && td < bd)) age--;
  return age;
}
