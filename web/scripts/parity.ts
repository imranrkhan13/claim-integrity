// Parity harness: the Python checker (out/results.json) is the reference.
// Runs the TypeScript port over the same corpus and asserts identical findings.
import { readFileSync } from 'node:fs';
import { checkDocument, type Doc } from '../src/lib/checker';

const root = new URL('../../', import.meta.url).pathname;
const corpus = JSON.parse(readFileSync(root + 'corpus/corpus.json', 'utf8')) as { documents: Doc[] };
const py = JSON.parse(readFileSync(root + 'out/results.json', 'utf8')) as {
  documents: { pub_number: string; faults: { check: string; claim: number; kind: string; detail: string; span: string }[]; suppressed_count: number }[];
};

const key = (f: { check: string; claim: number; kind: string; span: string; detail: string }) =>
  `${f.check}|${f.claim}|${f.kind}|${f.span}|${f.detail}`;

let claimsCompared = 0;
let faultsCompared = 0;
const diffs: string[] = [];

for (const doc of corpus.documents) {
  const ref = py.documents.find((d) => d.pub_number === doc.pub_number);
  if (!ref) { diffs.push(`${doc.pub_number}: missing in Python output`); continue; }
  const got = checkDocument(doc);
  claimsCompared += doc.claims.length;
  faultsCompared += ref.faults.length;

  const a = ref.faults.map(key).sort();
  const b = got.faults.map(key).sort();
  const countA = new Map<string, number>();
  const countB = new Map<string, number>();
  for (const k of a) countA.set(k, (countA.get(k) ?? 0) + 1);
  for (const k of b) countB.set(k, (countB.get(k) ?? 0) + 1);
  for (const k of new Set([...countA.keys(), ...countB.keys()])) {
    const ca = countA.get(k) ?? 0, cb = countB.get(k) ?? 0;
    if (ca !== cb) diffs.push(`${doc.pub_number}: python ${ca} vs ts ${cb} :: ${k}`);
  }
  if (ref.suppressed_count !== got.suppressed.length) {
    diffs.push(`${doc.pub_number}: suppressed python ${ref.suppressed_count} vs ts ${got.suppressed.length}`);
  }
}

console.log(JSON.stringify({
  documents: corpus.documents.length,
  claims_compared: claimsCompared,
  findings_compared: faultsCompared,
  divergences: diffs.length,
  first_divergences: diffs.slice(0, 10),
}, null, 1));
if (diffs.length) process.exit(1);
