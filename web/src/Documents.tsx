import { useEffect, useMemo, useState } from 'react';
import { checkDocument, type Doc, type Fault } from './lib/checker';
import ClaimText from './ClaimText';

const LABEL: Record<string, string> = {
  antecedent_basis: 'Antecedent basis',
  dependencies: 'Broken dependency',
  terminology: 'Terminology',
};

export default function Documents({ docs }: { docs: Doc[] }) {
  const initial = useMemo(() => {
    const m = /doc=([A-Z0-9]+)/.exec(location.hash);
    return m && docs.some((d) => d.pub_number === m[1]) ? m[1] : docs[0]?.pub_number ?? '';
  }, [docs]);
  const [selected, setSelected] = useState(initial);
  const doc = docs.find((d) => d.pub_number === selected)!;
  const result = useMemo(() => checkDocument(doc), [doc]);

  useEffect(() => { history.replaceState(null, '', '#doc=' + doc.pub_number); }, [doc.pub_number]);

  const byClaim = useMemo(() => {
    const m = new Map<number, Fault[]>();
    for (const f of result.faults) {
      if (!m.has(f.claim)) m.set(f.claim, []);
      m.get(f.claim)!.push(f);
    }
    return m;
  }, [result]);

  return (
    <main>
      <div className="picker">
        <label htmlFor="doc">Application</label>
        <select id="doc" value={selected} onChange={(e) => setSelected(e.target.value)}>
          {docs.map((d) => (
            <option key={d.pub_number} value={d.pub_number}>
              {d.pub_number} — {d.title}
            </option>
          ))}
        </select>
      </div>

      <p className="provenance">
        {doc.pub_number}
        {doc.publication_date ? ` · ${doc.publication_date}` : ''}
        {' · '}
        <a href={doc.source_url} target="_blank" rel="noreferrer">source</a>
      </p>

      {doc.canceled && doc.canceled.length > 0 && (
        <p className="provenance">
          {doc.canceled.map(([a, b]) => (a === b ? `Claim ${a} is` : `Claims ${a}–${b} are`)).join('; ')} cancelled in the published set.
        </p>
      )}

      <p className="summary">
        {result.faults.length === 0
          ? `No findings in ${doc.claims.length} claims.`
          : `${result.faults.length} findings in ${byClaim.size} of ${doc.claims.length} claims.`}
      </p>

      <ol className="claims">
        {doc.claims.map((c) => {
          const fs = byClaim.get(c.num) ?? [];
          return (
            <li key={c.num} className="claim">
              <span className="cnum">{c.num}</span>
              <div>
                <p><ClaimText text={c.text} spans={fs.map((f) => f.span)} /></p>
                {fs.map((f, i) => (
                  <p className="line" key={i}>
                    <span className="what">{LABEL[f.check] ?? f.check} · deterministic</span>{' '}
                    {f.detail}. <span className="sugg">Suggested: {suggestion(f)}</span>
                  </p>
                ))}
              </div>
            </li>
          );
        })}
      </ol>
    </main>
  );
}

function article(word: string): string {
  const w = word.trim().toLowerCase();
  if (!w) return 'a';
  if (/^(hour|honest|honour|honor)/.test(w)) return 'an';
  if ('aeiou'.includes(w[0])) return /^(uni|use|user|usu|eu|one)/.test(w) ? 'a' : 'an';
  return 'a';
}

function suggestion(f: Fault): string {
  const term = f.span.replace(/^the /, '').replace(/\|/g, 'or').trim();
  const plural = /s$/.test(term) && !/ss$/.test(term);
  switch (f.kind) {
    case 'no_antecedent':
      return plural
        ? `introduce it at its first use, e.g. “${term} …”, or point this reference at the term as introduced.`
        : `introduce it at its first use, e.g. “${article(term)} ${term} …”, or point this reference at the term as introduced.`;
    case 'missing_claim':
      return 'correct the dependency to a claim that exists, or restore the cancelled claim.';
    case 'forward_reference':
      return 'a claim may only depend on an earlier claim; renumber or reverse it.';
    case 'self_reference':
      return 'a claim cannot depend on itself; point it at an earlier claim.';
    case 'multiple_dependent_on_multiple':
      return 'make this claim single-dependent, or rewrite the claim it points at.';
    case 'variant_forms':
      return 'use one form of the term throughout the claims.';
    default:
      return 'review this finding.';
  }
}
