import { useEffect, useState } from 'react';

type Check = { documents: number; claims_labelled: number; predicted_claims: number; true_faulty_claims: number; tp: number; fp: number; fn: number; precision: number; recall: number };
type Scores = { all_labelled: { antecedent_basis: Check; dependencies: Check } };

export default function Scores() {
  const [s, setS] = useState<Scores | null>(null);
  const [suppressed, setSuppressed] = useState<number | null>(null);
  useEffect(() => {
    fetch('data/scores.json').then((r) => r.json()).then(setS).catch(() => {});
    fetch('data/meta.json').then((r) => r.json()).then((m) => setSuppressed(m.suppressed_total)).catch(() => {});
  }, []);
  if (!s) return <p className="muted">Loading the scores…</p>;
  const A = s.all_labelled.antecedent_basis;
  const D = s.all_labelled.dependencies;

  return (
    <main className="scores">
      <h2>The two scored checks</h2>
      <p className="muted">Labelled by hand, claim by claim, by reading the claims. Scored at claim level: a claim counts as caught if the checker flagged anything in it.</p>
      <table className="grid">
        <thead>
          <tr><th>check</th><th className="n">documents</th><th className="n">claims</th><th className="n">faulty</th><th className="n">caught</th><th className="n">false alarms</th><th className="n">missed</th><th className="n">precision</th><th className="n">recall</th></tr>
        </thead>
        <tbody>
          <tr>
            <td><b>Broken dependencies</b><div className="muted small">missing, self and forward references; a multiple dependent claim pointing at another multiple dependent claim</div></td>
            <td className="n">{D.documents}</td><td className="n">{D.claims_labelled}</td><td className="n">{D.true_faulty_claims}</td>
            <td className="n">{D.tp}</td><td className="n">{D.fp}</td><td className="n">{D.fn}</td>
            <td className="n"><b>{D.precision.toFixed(2)}</b></td><td className="n"><b>{D.recall.toFixed(2)}</b></td>
          </tr>
          <tr>
            <td><b>Antecedent basis</b><div className="muted small">a “the X” or “said X” with no earlier introduction in the claim or any claim it depends on</div></td>
            <td className="n">{A.documents}</td><td className="n">{A.claims_labelled}</td><td className="n">{A.true_faulty_claims}</td>
            <td className="n">{A.tp}</td><td className="n">{A.fp}</td><td className="n">{A.fn}</td>
            <td className="n"><b>{A.precision.toFixed(2)}</b></td><td className="n"><b>{A.recall.toFixed(2)}</b></td>
          </tr>
        </tbody>
      </table>
      <p className="muted small">Terminology: 2 flags corpus-wide, both true on reading, recall not measured. Support: withdrawn, below.</p>

      <h3>How the antecedent check got here</h3>
      <table className="grid">
        <thead><tr><th>configuration</th><th className="n">documents</th><th className="n">claims</th><th className="n">precision</th><th className="n">recall</th></tr></thead>
        <tbody>
          <tr><td>bare-noun rule off (<code>CI_BARE_INTRO=0</code>)</td><td className="n">14</td><td className="n">222</td><td className="n">0.87</td><td className="n">0.93</td></tr>
          <tr><td><b>bare-noun rule on (shipped)</b></td><td className="n">14</td><td className="n">222</td><td className="n"><b>0.97</b></td><td className="n"><b>0.88</b></td></tr>
        </tbody>
      </table>
      <p className="muted small">Both rows come from <code>python3 src/ab.py</code> over the same labelled claims, so they can be re-run rather than taken on trust. The rule removed 5 false alarms (6 to 1) and gave up 2 catches (40 to 38). That trade is the design of the check. Two earlier passes on the first three documents read 0.86/0.55 and then 0.92/1.00; those builds are not in this tree, so those numbers cannot be re-run and are not shown as rows.</p>

      <h3>The ceiling, and why it is there</h3>
      <p>Five misses remain and they are all one family: <b>“a fluid channel” followed by “the fluid”</b> (US20230233760A1 claims 1, 2, 9, 19 and 20). A term now counts as introduced if it appears anywhere earlier in the claim without “the” or “said” in front of it, and “fluid” does appear earlier. Fixing it properly means knowing which word is the head of a noun phrase, which is a part-of-speech problem rather than a pattern-matching one. <b>Treat 0.88 as the practical recall of this design.</b> The one remaining false alarm is “the following formula 1” in EP4152441A1.</p>

      <h3>What the skip lists suppress</h3>
      <p>{suppressed ?? 153} references in the corpus are dropped by the idiom and measurement lists before they are ever reported. That is the count of places a fault could be hiding; the full list, with the span and the reason for each, is in <code>out/results.json</code>.</p>

      <h3 className="warnbar">Withdrawn: specification support</h3>
      <p>The support check compared claim terms against the description. It is withdrawn because term matching cannot answer the question. <b>US20250127443A1</b> is the case that killed it: its claims are to a bodily fluid collection device and say “housing” throughout, while its description discusses the subject but never uses the word “housing”. A lexical proxy reads that as “no basis in the description”, which is false. Telling “the term is absent” from “the term is expressed differently” is the whole job of a support check.</p>

      <h3>What the tool does not do</h3>
      <p>It does not decide whether a claim is valid, novel or infringed, and it never edits a claim. Every finding carries a suggested rewrite that a person reads and accepts.</p>
    </main>
  );
}
