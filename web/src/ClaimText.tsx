// Highlights the faulting span inside the claim text. Spans are literal strings from the checker.
export default function ClaimText({ text, spans }: { text: string; spans: string[] }) {
  const wanted = spans
    .flatMap((s) => s.split('|'))
    .map((s) => s.trim())
    .filter((s) => s.length > 2)
    .sort((a, b) => b.length - a.length);
  if (!wanted.length) return <>{text}</>;

  const parts: { text: string; hit: boolean }[] = [];
  let rest = text;
  while (rest.length) {
    let best: { idx: number; len: number } | null = null;
    const lower = rest.toLowerCase();
    for (const w of wanted) {
      const idx = lower.indexOf(w.toLowerCase());
      if (idx >= 0 && (!best || idx < best.idx || (idx === best.idx && w.length > best.len))) best = { idx, len: w.length };
    }
    if (!best) { parts.push({ text: rest, hit: false }); break; }
    if (best.idx > 0) parts.push({ text: rest.slice(0, best.idx), hit: false });
    parts.push({ text: rest.slice(best.idx, best.idx + best.len), hit: true });
    rest = rest.slice(best.idx + best.len);
  }
  return <>{parts.map((p, i) => (p.hit ? <mark key={i}>{p.text}</mark> : <span key={i}>{p.text}</span>))}</>;
}
