export function fuzzyScore(query: string, text: string): number | null {
  const needle = query.trim().toLowerCase();
  const hay = text.toLowerCase();
  if (needle === '') return 0;
  if (hay.includes(needle)) return 1000 - hay.indexOf(needle);
  let score = 0;
  let from = 0;
  let streak = 0;
  for (const ch of needle) {
    const at = hay.indexOf(ch, from);
    if (at === -1) return null;
    streak = at === from ? streak + 1 : 0;
    score += 10 + streak * 5 - (at - from);
    from = at + 1;
  }
  return score;
}

export interface Scored<T> {
  item: T;
  score: number;
}

export function fuzzyFilter<T>(query: string, items: T[], label: (item: T) => string): T[] {
  const scored: Scored<T>[] = [];
  for (const item of items) {
    const score = fuzzyScore(query, label(item));
    if (score !== null) scored.push({ item, score });
  }
  return scored.sort((a, b) => b.score - a.score).map((entry) => entry.item);
}
