# Claim-integrity checker

Checks the claims of published patent applications for defects, with a suggested rewrite for
each finding. Runs offline: the deterministic checker needs no model, no key, no network.

**Live:** https://imranrkhan13.github.io/claim-integrity/ (the app runs the same checks in the
browser; `#doc=US20220240916A1` is a direct link to one application).

## What it checks

| check | how | status |
|---|---|---|
| Antecedent basis | finds `the X` / `said X` and asks whether X was introduced earlier in the claim or in any claim it depends on | deterministic, scored |
| Broken dependencies | missing, self and forward references, and a multiple dependent claim referring to another multiple dependent claim (35 USC 112(e), EPC R.43(4)) | deterministic, scored |
| Inconsistent terminology | the same term written two ways across the claims ("dual band" / "dual-band") | deterministic, precision checked, recall not measured |
| Specification support | claim language looked for in the description | **withdrawn** - see below |

## Corpus

24 real published applications, 12 US (US20xx…A1) and 12 EP (EP…A1), 391 claims, read
2026-12-23. `corpus/manifest.json` records each publication number, title, publication date
and the URL it came from. No claim is invented or edited.

Full text was read from Google Patents through a browser (the direct route was rate-limited
and the official USPTO PDFs carry no text layer). EP text is Google's English rendering, so
EP claims filed in German or French are machine translations.

## Measured results

Labelled by hand, claim by claim, by reading the claims. Labels and the reason for each are
in `labels/labels.jsonl`. 19 of the 24 documents are labelled; 14 of those were read in full
for antecedent basis, 5 were read only for dependencies.

Both antecedent rows below are produced from this tree by `python3 src/ab.py`, on the same
222 labelled claims, so the comparison is reproducible rather than remembered:

| configuration | documents | claims | faulty claims | caught | false alarms | missed | precision | recall |
|---|---|---|---|---|---|---|---|---|
| antecedent basis, bare-noun rule off (`CI_BARE_INTRO=0`) | 14 | 222 | 43 | 40 | 6 | 3 | 0.87 | 0.93 |
| antecedent basis, bare-noun rule on (default) | 14 | 222 | 43 | 38 | 1 | 5 | 0.974 | 0.884 |
| broken dependencies | 19 | 293 | 48 | 48 | 0 | 0 | 1.00 | 1.00 |

The rule costs 5 points of recall and buys 10 of precision. The five claims it gives up are
the "a fluid channel" then "the fluid" family, which the rule now accepts; the false alarms
it removes were references to a phrase that had been introduced bare, earlier in the claim.

An earlier build measured 0.70/0.93 on the same documents. That build also reported the same
repeated reference once per occurrence, which inflated its false alarms, so its numbers are
not comparable with these and are not shown as a row.

On the three documents scored first, the antecedent check reads 1.00/0.545 today; the five
misses are the same family.

Terminology: 2 flags corpus-wide, both true on reading; recall not measured.

## What the skip lists suppress

Every reference the idiom and measurement lists drop is written into `out/results.json`
under the document's `suppressed` list, with the span and which list dropped it. Current
corpus: 153 suppressed references (145 measurement/idiom nouns, 7 single adjectives, 1 idiom).
That is the count of places a fault could be hiding; a reader can open the list and check any
of them.

## Known failures, named

- **Five misses, all one family.** "a fluid channel" then "the fluid" (US20230233760A1 claims
  1, 2, 9, 19, 20). A bare introduction anywhere in the claim now counts, so the checker
  stays quiet. This is the deliberate trade that buys the precision.
- **One false alarm left** in the labelled set: "the following formula 1" in EP4152441A1.
- **Noun-phrase segmentation is heuristic.** It trims at prepositions, participles, -ing/-ly
  words and past participles, with whitelists for adjective participles ("crossed",
  "tube-shaped", "polarized"). An unusual claim style will still produce noisy spans.
- **Compound references** ("the proximal and distal ends") are split on and/or and each part
  is checked, so one introduced part satisfies the whole.
- **A part-of-speech guard was tried and left off.** Requiring a determiner or preposition
  before a bare introduction catches the same 38 faulty claims and adds five false alarms:
  precision 0.974 to 0.864 with recall unchanged. It is in `src/checker.py`, commented out,
  with the measurement beside it.
- **Dependencies are the strong check** because they are decidable from the claim text: claim
  numbering, forward references, and multiple-dependent-on-multiple (EPC R.43(4), 35 USC
  112(e)). 48 faulty claims in 19 documents, all found, no false alarms.

## Withdrawn: specification support

The support check is withdrawn because a term-matching proxy cannot judge support. The
clearest case is US20250127443A1: its claims use "housing" 16 times across 20 claims, and its
description, published under a title about open microfluidic channels, never uses the word
once. Either the description is not the description of these claims, or the published record
mixed two documents. The tool cannot tell which, and a lexical proxy reads the mismatch as
"no basis in the description", which is the wrong answer either way. That finding
matters more than the check did: it means any description-based check has to verify its
description against the published document first. The check returns when the 24 descriptions
are verified.

## The model layer

`src/llm.py` is an adapter (OpenAI-compatible base URL, model and key from the environment).
It would judge whether the description supports the claim as a whole and write a real rewrite
per finding instead of the template wording. It is off; nothing above depends on it.

## Run

```
python3 src/build_corpus.py   # corpus.json from the fetched documents
python3 src/checker.py        # deterministic checks -> out/results.json
python3 src/rewrite.py        # template suggestion per finding
python3 src/evaluate.py       # scores vs labels -> out/scores.json
python3 src/report.py         # out/report.html
```

## Licence and requirements

MIT licence (see LICENSE). Python 3.9 or later, standard library only: no install, no key, no
network. `make check` regenerates `out/results.json`, `out/scores.json` and `out/report.html`;
`out/report.html` is the page to hand to a reader and opens from the filesystem.
`python3 src/ab.py` re-runs the before/after comparison above and leaves the tree in the
default configuration.

## The web app (web/)

Vite + React + TypeScript, no backend. The checker is ported to TypeScript in
`web/src/lib/checker.ts` and runs in the browser, so the whole tool is a static site.

```
cd web && npm install && npm run dev      # local
cd web && npm run build                   # static output in web/dist
npx tsx scripts/parity.ts                 # asserts the port matches the Python
npx tsx scripts/ui-test.ts                # drives the built app in headless Chrome
```

**One screen.** A single application picker at the top, one quiet line of provenance
(publication number, date, source link), then the claims in reading order. Each fault is
marked where it sits: the offending span highlighted inside the claim, and one line under it
naming the check, saying what is wrong, and giving the suggested wording. No run button: the
checks run when the document opens. Scores sit behind one small link.

**Parity.** `scripts/parity.ts` runs the TypeScript checker over the same 24 documents and
compares every finding with the Python reference (`out/results.json`): 24 documents, 391
claims, 285 findings compared, **0 divergences**. The Python is the reference; if the two ever
disagree the port is wrong.

The port found two bugs in the Python, both fixed in both: the suppression log counted each
suppressed reference once per pass (three times), so the earlier "459 suppressed" figure was
inflated and the corpus figure is 153; and the same reference repeated inside one claim was
reported once per occurrence, so 291 findings were really 285 faults.

**UI test.** `scripts/ui-test.ts` drives the built app in headless Chrome with puppeteer-core
and the system browser, no download. 24 assertions, all passing: the picker lists all 24
documents and opens the deep-linked one, claims and finding lines match the corpus and
`out/results.json` exactly, the faulting spans are highlighted, the provenance line carries the
number, date and source link, no run button exists, switching the picker re-renders the
document, the Scores link opens two tables carrying the precision, recall and labelled counts
from `scores.json`, the withdrawn-support paragraph and the named ceiling, the cancelled-claim note on
US20220240916A1, the claim 11 forward reference, and at 390 px there is no horizontal
overflow.

Not covered by the test: only three documents are opened, nothing about colour or typography,
no keyboard or screen-reader test, and it runs against the built bundle rather than a dev server.

## Claim sets, reconciled

`python3 src/audit_corpus.py` checks every document's claim numbering against its published
claim set: first claim, last claim, count, and whether each gap is explained by a cancellation
notice printed in the publication. All 24 documents reconcile, 0 unexplained gaps, 391 claims.

| publication | first | last | claims | cancelled in the published set |
|---|---|---|---|---|
| US20160097022A1 | 29 | 40 | 12 | claims 1-28 |
| US20220240916A1 | 6 | 23 | 18 | claims 1-5 |
| US20250127443A1 | 2 | 21 | 20 | claim 1 |
| US20230076013A1 | 1 | 24 | 24 | claims 25-43 |

The other 20 documents are numbered 1..N with no gaps. US claim numbers come from the text
itself; EP claim numbers are positional, because the extracted text does not carry them.

## Deploying to GitHub Pages

Published from this repository at https://imranrkhan13.github.io/claim-integrity/.

The app is a static site. `vite.config.ts` sets `base` to `/claim-integrity/` for a project
page (`VITE_BASE=/` overrides it for a root deploy), and `.github/workflows/pages.yml` builds
`web/` and deploys `web/dist` on every push to `main`. The UI test serves the built app from
the same `/claim-integrity/` subpath, so it exercises the deployed shape rather than a
root-relative one.
