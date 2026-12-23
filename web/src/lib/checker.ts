// Faithful TypeScript port of src/checker.py. Same regexes, same order of operations.
// The Python checker is the reference; scripts/parity.ts asserts the two agree.

export type Claim = { num: number; text: string };
export type Doc = {
  pub_number: string; office: string; title: string; publication_date?: string;
  application_number?: string; assignee?: string; claims: Claim[];
  description?: string; source_url?: string; source?: string; canceled?: number[][];
};
export type Fault = {
  check: 'antecedent_basis' | 'dependencies' | 'terminology' | 'support';
  claim: number; kind: string; detail: string; span: string; suggestion?: string;
};

const REF_NUM = /\(\s*\d+[a-z]?\s*\)/g;
const STOP = new Set(`the a an of to in on at by for with from and or nor as is are was were be been being that this these those
which wherein whereby such said each other same plurality least one more first second third fourth fifth sixth
claim claims method system device apparatus process use thereof therein thereto having comprises comprising
according any all`.split(/\s+/));

export const clean = (t: string): string =>
  t.replace(REF_NUM, ' ').replace(/[\u2011\u2013\u2014]/g, '-').replace(/\s+/g, ' ').trim();

export const toks = (s: string): string[] => s.toLowerCase().match(/[a-z0-9][a-z0-9\-']*/g) ?? [];
const despace = (t: string): string => t.toLowerCase().replace(/[\s\-]+/g, '');
export const canon = (t: string): string => {
  const x = despace(t);
  if (x.length > 4 && /(ses|xes|zes|ches|shes)$/.test(x)) return x.slice(0, -2);
  if (x.length > 3 && x.endsWith('s') && !x.endsWith('ss')) return x.slice(0, -1);
  return x;
};

const CLAIM_REF = /\bclaims?[\s,]+((?:\d+\s*(?:-|to|,|or|and)\s*)+\d+|\d+)/i;
export function dependencies(text: string): [number[], boolean] {
  const m = CLAIM_REF.exec(text);
  if (!m) return [[], false];
  const seg = m[1];
  const rng = /^(\d+)\s*(?:-|to)\s*(\d+)$/.exec(seg);
  if (rng) {
    const a = +rng[1], b = +rng[2];
    if (b >= a) return [Array.from({ length: b - a + 1 }, (_, i) => a + i), b > a];
    return [[], false];
  }
  const nums = (seg.match(/\d+/g) ?? []).map(Number);
  return [Array.from(new Set(nums)).sort((x, y) => x - y), nums.length > 1];
}

const NP = "((?:[a-z0-9][a-z0-9\\-']*\\s+){0,4}[a-z0-9][a-z0-9\\-']*)";
const INTRO = new RegExp(`(?=\\b(a|an|at\\s+least\\s+one|one\\s+or\\s+more|a\\s+plurality\\s+of|a\\s+pair\\s+of|a\\s+set\\s+of|two|three|four)\\s+${NP})`, 'gi');
const INTRO4 = new RegExp(`(?=\\b(first|second|third|fourth)\\s*(?:,|and|or)\\s*(first|second|third|fourth)\\s+${NP})`, 'gi');
const INTRO3 = new RegExp(`(?=\\b(?:multiple|several|various|numerous|a\\s+number\\s+of)\\s+${NP})`, 'gi');
const INTRO2 = new RegExp(`(?=\\b(?:comprising|comprises|including|includes|containing|contains|having|further\\s+comprising|which\\s+comprises)\\s+${NP})`, 'gi');
const DEFIN = new RegExp(`\\b(the|said)\\s+${NP}`, 'gi');

export const SUPPRESSED: { span: string; reason: string }[] = [];
const SKIP_NOUN = new Set(`formula preceding foregoing following point providing skin cycle both thickness temperature pressure pore pores surface surfaces diameter distance size
weight ratio amount length width height depth volume area number two three four first second third range group presence absence solubility plurality combination mixture
remainder rest end top bottom use same like following invention case event example`.split(/\s+/));
const SKIP_REF = new Set(`present invention|invention|same|following|like|group consisting of|plurality|range of|range from|group consisting|presence of|absence of|solubility of|use of|combination thereof|mixtures thereof|amount of|remainder of|rest of|end of|top of|bottom of|at least one|above|below|foregoing|aforesaid|remaining|other|others|entire`.split('|'));

const PREP = new Set(`through between within during into onto over under about across along against upon via per thereof therein thereto therefrom whereas toward towards without inside outside above below after before around behind beyond near past since until whose whom what where how why`.split(/\s+/));
const BREAK = new Set(`that which wherein whereby whereof when while if so such being is are was were be been comprising
comprises including includes included having has have had configured adapted operable operative arranged disposed located
coupled mounted attached connected secured provided formed extending defined defining selected chosen based operative
positioned placed situated projected received inserted removed rotated moved driven caused allowed permitted made done used
proceeds proceed occurs occur remains remain exists exist extends runs faces covers contacts defines forms includes
comprised consists consisting slopes spans ranges projects overlies underlies surrounds
supports receives contains holds carries bears engages abuts meets crosses passes lies sits rests opens closes ends starts
begins terminates
to of in on at by for with from and or as than respectively further therein thereof thereto each any all other`.split(/\s+/));
const ED_OK = new Set(`crossed shaped curved tapered coated layered threaded doped textured inclined angled slotted grooved perforated elongated extended spaced stacked nested meshed filtered plated etched printed molded welded bonded sealed biased polarized serrated ribbed stepped keyed`.split(/\s+/));
const ING_OK = new Set(`housing ring spring opening bearing coating molding winding casing string thing fitting lining sleeve setting reading wiring tubing piping mounting sealing layer`.split(/\s+/));

function npTrim(ts: string[]): string[] {
  let arr = ts.slice();
  if (arr.length && ['a', 'an', 'the', 'said'].includes(arr[0])) arr = arr.slice(1);
  const out: string[] = [];
  for (const t of arr) {
    if (BREAK.has(t) || PREP.has(t)) break;
    if (out.length && t.endsWith('ing') && !ING_OK.has(t)) break;
    if (out.length && /(ly|ward|wise)$/.test(t)) break;
    if (out.length && t.endsWith('ed') && !t.includes('-') && !ED_OK.has(t) && !['bed', 'shed', 'thread', 'speed', 'feed', 'need', 'reed', 'breed'].includes(t)) break;
    out.push(t);
    if (out.length >= 5) break;
  }
  return out;
}

export type Term = { pos: number; surf: string; phrase: string };
function terms(re: RegExp, text: string, group: number): Term[] {
  const out: Term[] = [];
  for (const m of text.matchAll(re)) {
    let ts = npTrim(toks(m[group] ?? ''));
    while (ts.length && STOP.has(ts[ts.length - 1])) ts = ts.slice(0, -1);
    if (!ts.length) continue;
    out.push({ pos: m.index ?? 0, surf: m[0], phrase: ts.join(' ') });
  }
  return out;
}

export function introduced(text: string): Term[] {
  const res: Term[] = [];
  for (const m of text.matchAll(INTRO4)) {
    const np = npTrim(toks(m[3] ?? ''));
    if (!np.length) continue;
    for (const a of [m[1], m[2]]) {
      const ph = `${a} ${np.join(' ')}`;
      res.push({ pos: m.index ?? 0, surf: ph, phrase: ph });
    }
  }
  for (const t of [...terms(INTRO, text, 2), ...terms(INTRO2, text, 1), ...terms(INTRO3, text, 1)]) {
    const tk = toks(t.phrase);
    if (SKIP_REF.has(despace(t.phrase))) continue;
    if (tk.length === 1 && SKIP_NOUN.has(tk[0])) continue;
    res.push(t);
  }
  res.sort((a, b) => a.pos - b.pos || (a.surf < b.surf ? -1 : a.surf > b.surf ? 1 : 0));
  return res;
}

export function definite(text: string): Term[] {
  const res: Term[] = [];
  for (const t of terms(DEFIN, text, 2)) {
    const tk = toks(t.phrase);
    if (SKIP_REF.has(despace(t.phrase))) { SUPPRESSED.push({ span: t.surf, reason: 'idiom list' }); continue; }
    if (tk.length && SKIP_NOUN.has(tk[tk.length - 1])) { SUPPRESSED.push({ span: t.surf, reason: 'measurement/idiom noun list' }); continue; }
    if (tk.length === 1 && /(al|ar|ive|ous|ic|ed)$/.test(tk[0]) && tk[0].length > 5) { SUPPRESSED.push({ span: t.surf, reason: 'single adjective, not a noun' }); continue; }
    res.push(t);
  }
  return res;
}

const FUNC = new Set(`is are was were be been being may can could will would should shall do does did has have had that which
wherein whereby whereof when while if then so such as to of in on at by for with from and or nor than comprising
comprises comprised including includes included having covers covering contains containing defines defining forms
forming extends extending provides providing receives receiving`.split(/\s+/));

function introducedAnywhere(text: string, phrase: string, beforePos: number): boolean {
  const ts = toks(phrase);
  if (!ts.length) return false;
  const pat = new RegExp(`\\b${ts.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('\\s+')}\\b`, 'gi');
  const head = text.slice(0, beforePos);
  for (const m of head.matchAll(pat)) {
    const start = m.index ?? 0;
    const before = head.slice(0, start).trim().split(/\s+/).filter(Boolean);
    const after = head.slice(start + m[0].length).trim().split(/\s+/).filter(Boolean);
    const prev = before.length ? before[before.length - 1].toLowerCase().replace(/^[.,;:]+|[.,;:]+$/g, '') : '';
    if (['the', 'said'].includes(prev)) continue;
    const nxt = after.length ? after[0].toLowerCase().replace(/^[.,;:()]+|[.,;:()]+$/g, '') : '';
    if (nxt === '' || FUNC.has(nxt) || /(ing|ed)$/.test(nxt) || !/^[a-z]/.test(nxt)) return true;
  }
  return false;
}

function matchRef(phrase: string, pool: Set<string>): string | null {
  const ts = toks(phrase);
  for (let n = ts.length; n >= 1; n--) {
    for (let s = 0; s + n <= ts.length; s++) {
      const cand = ts.slice(s, s + n).join(' ');
      if (pool.has(canon(cand))) return cand;
    }
  }
  return null;
}

const splitPreamble = (text: string): string => {
  const m = /\bcomprising\b|\bcharacteri[sz]ed\b|:/i.exec(text);
  return m ? text.slice(0, m.index) : text;
};

export function checkDocument(doc: Doc): { faults: Fault[]; suppressed: { span: string; reason: string }[] } {
  SUPPRESSED.length = 0;
  const claims = doc.claims.map((c) => ({ num: c.num, text: clean(c.text) }));
  const byNum = new Map<number, { num: number; text: string }>(claims.map((c) => [c.num, c]));
  const deps = new Map<number, [number[], boolean]>();
  for (const c of claims) {
    let [r, m] = dependencies(c.text);
    if (!r.length && /(?:of|in|to)\s+any\s+(?:one\s+)?(?:of\s+(?:the\s+)?)?(?:preceding|foregoing|previous)\s+claims?/i.test(c.text)) {
      r = Array.from({ length: c.num - 1 }, (_, i) => i + 1);
      m = true;
    }
    deps.set(c.num, [r, m]);
  }
  const faults: Fault[] = [];
  const defs = new Map<number, Term[]>();
  for (const c of claims) defs.set(c.num, definite(c.text)); // one pass: log each suppressed reference once

  const multiDep = new Set<number>();
  for (const c of claims) {
    const [refs, multi] = deps.get(c.num)!;
    if (multi) multiDep.add(c.num);
    for (const r of refs) {
      if (r === c.num) faults.push({ check: 'dependencies', claim: c.num, kind: 'self_reference', detail: `claim ${c.num} depends on itself`, span: `claim ${r}` });
      else if (!byNum.has(r)) faults.push({ check: 'dependencies', claim: c.num, kind: 'missing_claim', detail: `claim ${c.num} depends on claim ${r}, which is not in this claim set`, span: `claim ${r}` });
      else if (r > c.num) faults.push({ check: 'dependencies', claim: c.num, kind: 'forward_reference', detail: `claim ${c.num} depends on claim ${r}, which comes later`, span: `claim ${r}` });
    }
  }
  for (const c of claims) {
    const [refs, multi] = deps.get(c.num)!;
    if (!multi) continue;
    for (const r of refs) {
      if (multiDep.has(r) && r < c.num) {
        faults.push({ check: 'dependencies', claim: c.num, kind: 'multiple_dependent_on_multiple', detail: `claim ${c.num} depends on several claims, and so does claim ${r}`, span: `claim ${r}` });
      }
    }
  }

  for (const c of claims) {
    const anc = new Set<number>();
    const stack = [...deps.get(c.num)![0]];
    while (stack.length) {
      const r = stack.pop()!;
      if (anc.has(r) || !byNum.has(r)) continue;
      anc.add(r);
      stack.push(...deps.get(r)![0]);
    }
    const pool = new Set<string>();
    const ancSorted = [...anc].sort((a, b) => a - b);
    for (const r of ancSorted) {
      let pre = splitPreamble(byNum.get(r)!.text).trim();
      pre = pre.replace(/^(the|a|an|said)\s+/i, '');
      const tp = toks(pre);
      if (pre && tp.length <= 12) {
        for (let i = 0; i < tp.length; i++) for (let j = i + 1; j <= tp.length; j++) pool.add(canon(tp.slice(i, j).join(' ')));
      }
    }
    const addPhrase = (ph: string) => {
      const ts = toks(ph);
      for (let i = 0; i < ts.length; i++) pool.add(canon(ts.slice(i).join(' ')));
    };
    for (const r of ancSorted) for (const t of introduced(byNum.get(r)!.text)) addPhrase(t.phrase);

    const introHere = introduced(c.text);
    const introPos = new Map<string, number>();
    for (const t of introHere) {
      const ts = toks(t.phrase);
      for (let i = 0; i < ts.length; i++) {
        const k = canon(ts.slice(i).join(' '));
        if (!introPos.has(k)) introPos.set(k, t.pos);
      }
    }
    for (const d of defs.get(c.num)!) {
      const avail = new Set(pool);
      for (const [k, v] of introPos) if (v < d.pos) avail.add(k);
      const parts = /(\s(?:and|or)\s)|(,\s)/.test(d.phrase) ? d.phrase.split(/\s+(?:and|or)\s+|,\s*/) : [d.phrase];
      let ok = matchRef(d.phrase, avail) !== null || parts.some((q) => toks(q).length > 0 && matchRef(q, avail) !== null);
      if (!ok && introducedAnywhere(c.text, d.phrase, d.pos)) ok = true;
      if (!ok) faults.push({ check: 'antecedent_basis', claim: c.num, kind: 'no_antecedent', detail: `\u201cthe ${d.phrase}\u201d appears here before the claim introduces it`, span: 'the ' + d.phrase });
    }
  }

  const claimTerms = new Map<string, Set<number>>();
  for (const c of claims) for (const t of [...introduced(c.text), ...defs.get(c.num)!]) {
    const k = t.phrase.toLowerCase();
    if (!claimTerms.has(k)) claimTerms.set(k, new Set());
    claimTerms.get(k)!.add(c.num);
  }
  const surfaces = [...claimTerms.keys()].sort();
  for (let i = 0; i < surfaces.length; i++) {
    for (let j = i + 1; j < surfaces.length; j++) {
      const a = surfaces[i], b = surfaces[j];
      if (despace(a) !== despace(b) || a === b) continue;
      const ca = [...claimTerms.get(a)!].sort((x, y) => x - y);
      const cb = [...claimTerms.get(b)!].sort((x, y) => x - y);
      faults.push({ check: 'terminology', claim: ca[0], kind: 'variant_forms', detail: `\u201c${a}\u201d and \u201c${b}\u201d are the same term written two ways (claims [${ca.join(', ')}] / [${cb.join(', ')}])`, span: `${a} | ${b}` });
    }
  }
  // the same reference repeated inside one claim is one drafting error, not three
  const seen = new Set<string>();
  const uniq = faults.filter((f) => {
    const k = `${f.claim}|${f.check}|${f.kind}|${f.span}|${f.detail}`;
    if (seen.has(k)) return false;
    seen.add(k);
    return true;
  });
  return { faults: uniq, suppressed: [...SUPPRESSED] };
}
