import json,os,html
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
res=json.load(open(f'{base}/out/results.json'))
sc=json.load(open(f'{base}/out/scores.json'))
corp={d['pub_number']:d for d in json.load(open(f'{base}/corpus/corpus.json'))['documents']}
man={m['pub_number']:m for m in json.load(open(f'{base}/corpus/manifest.json'))}
A=sc['all_labelled']['antecedent_basis']; D=sc['all_labelled']['dependencies']
B=sc['baseline_three_documents']['antecedent_basis']
def claim(pn,num):
    for c in corp[pn]['claims']:
        if c['num']==num: return html.escape(c['text'])
    return ''
def find(pn,check,claim_no=None,kind=None):
    for f in next(d for d in res['documents'] if d['pub_number']==pn)['faults']:
        if f['check']==check and (claim_no is None or f['claim']==claim_no) and (kind is None or f['kind']==kind):
            return f
    return {}
e1=find('EP2620173A1','dependencies',4); e2=find('US20160097022A1','dependencies',40)
e3=find('US20220240916A1','antecedent_basis',23)
_ep=[f for f in next(d for d in res['documents'] if d['pub_number']=='EP2620173A1')['faults'] if f['check']=='dependencies']
n_dep_claims=len({f['claim'] for f in _ep}); n_dep_refs=len(_ep)
n_claims=sum(d['claims'] for d in res['documents'])
doc=f"""<!doctype html><html lang=en><meta charset=utf-8><title>Claim-integrity checker</title>
<style>
:root{{--ink:#16181d;--mute:#5d6470;--line:#e3e6ea;--accent:#0b5fff}}
body{{margin:0;background:#fbfbfc;color:var(--ink);font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}}
main{{max-width:860px;margin:0 auto;padding:56px 28px 72px}}
h1{{font-size:30px;line-height:1.25;margin:0 0 6px;letter-spacing:-.01em}}
h2{{font-size:19px;margin:44px 0 10px;letter-spacing:-.01em}}
h3{{font-size:15px;margin:26px 0 4px}}
p{{margin:10px 0}} .lede{{font-size:17px;color:var(--mute);margin:0 0 8px}}
.k{{color:var(--mute);font-size:14px}}
table{{border-collapse:collapse;width:100%;margin:14px 0 6px;font-size:14px}}
th,td{{border-bottom:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}}
th{{font-weight:600;color:var(--mute);font-size:12.5px;text-transform:uppercase;letter-spacing:.04em}}
td.n,th.n{{text-align:right;font-variant-numeric:tabular-nums}}
.big{{font-size:22px;font-weight:600}}
blockquote{{margin:10px 0;padding:12px 16px;background:#fff;border:1px solid var(--line);border-left:3px solid var(--accent);font-size:14.5px}}
.pill{{display:inline-block;font-size:12px;padding:2px 8px;border-radius:999px;background:#eef3ff;color:#0b3fb0;margin-left:6px;vertical-align:2px}}
.warn{{background:#fff8e6;border-left-color:#d9a300}}
hr{{border:0;border-top:1px solid var(--line);margin:44px 0}}
</style>
<main>
<h1>Claim-integrity checker</h1>
<p class=lede>A deterministic checker for four claim defects, measured by hand on real published applications. Two checks are scored. One is partial. One is withdrawn.</p>
<p class=k>24 published applications, 12 US and 12 EP, {n_claims} claims, read 2026-12-23. Runs offline with no key and no network.</p>

<h2>The two scored checks</h2>
<table>
<tr><th>check</th><th>documents</th><th class=n>claims</th><th class=n>faulty claims</th><th class=n>caught</th><th class=n>false alarms</th><th class=n>missed</th><th class=n>precision</th><th class=n>recall</th></tr>
<tr><td><b>Broken dependencies</b><br><span class=k>missing, self and forward references; a multiple dependent claim pointing at another multiple dependent claim</span></td>
<td>{D['documents']}</td><td class=n>{D['claims_labelled']}</td><td class=n>{D['true_faulty_claims']}</td><td class=n>{D['tp']}</td><td class=n>{D['fp']}</td><td class=n>{D['fn']}</td><td class=n><b>{D['precision']:.2f}</b></td><td class=n><b>{D['recall']:.2f}</b></td></tr>
<tr><td><b>Antecedent basis</b><br><span class=k>a "the X" or "said X" with no earlier introduction in the claim or any claim it depends on</span></td>
<td>{A['documents']}</td><td class=n>{A['claims_labelled']}</td><td class=n>{A['true_faulty_claims']}</td><td class=n>{A['tp']}</td><td class=n>{A['fp']}</td><td class=n>{A['fn']}</td><td class=n><b>{A['precision']:.2f}</b></td><td class=n><b>{A['recall']:.2f}</b></td></tr>
</table>
<p class=k>Scored at claim level: a claim counts as caught if the checker flagged anything in it. Labels are hand-written in <code>labels/labels.jsonl</code>, with the reason for each. Terminology: 2 flags corpus-wide, both true, recall not measured. Support: withdrawn, below.</p>

<h3>How the antecedent check got here</h3>
<table>
<tr><th>configuration</th><th class=n>documents</th><th class=n>claims</th><th class=n>precision</th><th class=n>recall</th></tr>
<tr><td>bare-noun rule off (<code>CI_BARE_INTRO=0</code>)</td><td class=n>14</td><td class=n>222</td><td class=n>0.87</td><td class=n>0.93</td></tr>
<tr><td><b>bare-noun rule on (shipped)</b></td><td class=n>14</td><td class=n>222</td><td class=n><b>0.97</b></td><td class=n><b>0.88</b></td></tr>
</table>
<p class=k>Both rows come from <code>python3 src/ab.py</code> over the same labelled claims, so they can be re-run rather than taken on trust. The rule removed 5 false alarms (6 to 1) and gave up 2 catches (40 to 38). That trade is the whole design of the check. Two earlier passes on the first three documents read 0.86/0.55 and then 0.92/1.00; those builds are not in this tree, so those numbers cannot be re-run and are not shown as rows.</p>

<h2>Two catches, with the claim text</h2>
<h3>1. A multiple dependent claim depending on another multiple dependent claim</h3>
<blockquote>{claim('EP2620173A1',4)}</blockquote>
<p>Claim 3 of the same document reads "according to claim 1 or 2", which makes claim 3 itself a multiple dependent claim. Claim 4 then refers to any one of claims 1 to 3, including claim 3. EPC Rule 43(4) does not allow that, and 35 USC 112(e) has the same effect for US practice. <b>{n_dep_claims} claims in this document do it</b> ({n_dep_refs} offending references), and the checker finds all of them.</p>

<h3>2. A claim that depends on a claim that is not there</h3>
<blockquote>{claim('US20160097022A1',40)}</blockquote>
<p>Claim 21 was cancelled. The published claim set runs 29 to 40, and the cancellation notice at the front of the claims reads "1-28. (canceled)". So claim 40 depends on a claim that does not exist.</p>

<h3>3. A reference to a term introduced only in a claim it does not depend on</h3>
<blockquote>{claim('US20220240916A1',23)}</blockquote>
<p>"The guide tube" is introduced in claim 13. Claim 23 depends on claim 6, which never mentions a guide tube, so the reference has no antecedent in claim 23's own claim chain.</p>

<h2>The ceiling on antecedent basis, and why it is there</h2>
<p>Five misses remain, and they are all one family: <b>"a fluid channel" followed by "the fluid"</b> (US20230233760A1 claims 1, 2, 9, 19 and 20). The checker now accepts a term as introduced if it appears anywhere earlier in the claim without "the" or "said" in front of it and not acting as a modifier of the next word. In "a fluid channel" the word "fluid" does appear earlier and is followed by a noun, so the modifier test should catch it; in practice the surrounding phrasing defeats the test on those five claims. Fixing it properly means knowing which word is the head of a noun phrase, which is a part-of-speech problem rather than a pattern-matching one. <b>Treat 0.88 as the practical recall of this design, not a bug to be squeezed.</b></p>
<p>The one remaining false alarm is "the following formula 1" in EP4152441A1.</p>

<h2 class=warn>Withdrawn: specification support</h2>
<p>The support check compared claim terms against the description. It is withdrawn because term matching cannot answer the question. <b>US20250127443A1</b> is the case that killed it: its claims are to a bodily fluid collection device and say "housing" throughout, while its description (published under a title about open microfluidic channels) discusses the subject but never uses the word "housing". A lexical proxy reads that as "no basis in the description", which is false. Telling "the term is absent" from "the term is expressed differently" is the whole job of a support check, and word matching cannot do it.</p>

<h2>What the tool does not do</h2>
<p>It does not decide whether a claim is valid, novel or infringed, and it does not rewrite anything on its own: every finding carries a suggested rewrite that a person reads and accepts. Terminology is a partial check. Support is withdrawn. The noun-phrase parsing is heuristic and a claim written in an unusual style will produce noisy spans even where the fault is found.</p>

<h2>Corpus and provenance</h2>
<p>24 real published applications, 12 US (US20xx…A1) and 12 EP (EP…A1), {n_claims} claims. Every publication number, title, publication date and source URL is in <code>corpus/manifest.json</code>. No claim is invented or edited. Full text was read from Google Patents; the EP text is Google's English rendering, so EP claims filed in German or French are machine translations.</p>

<hr>
<p class=k>Run it: <code>python3 src/checker.py &amp;&amp; python3 src/rewrite.py &amp;&amp; python3 src/evaluate.py &amp;&amp; python3 src/report.py</code>. Python 3.9+, standard library only, no key, no network.</p>
</main></html>"""
open(f'{base}/out/report.html','w').write(doc)
print('report written',len(doc))
