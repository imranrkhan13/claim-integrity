"""Reconcile every document's claim set with its published numbering.

Reports, per document: the first claim number, the last, the count, and every gap in the
numbering together with whether a published cancellation notice explains it.
"""
import json, os, re
base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
corpus = json.load(open(os.path.join(base, 'corpus', 'corpus.json')))

def canceled_ranges(raws):
    out = []
    for r in raws:
        m = re.match(r'^\s*(\d+)\s*-\s*(\d+)\s*\.?\s*\(cancel+ed\)', r, re.I)
        if m: out.append((int(m.group(1)), int(m.group(2)))); continue
        m2 = re.match(r'^\s*(\d+)\s*\.?\s*\(cancel+ed\)', r, re.I)
        if m2: out.append((int(m2.group(1)), int(m2.group(1))))
    return out

rows, unexplained_total = [], 0
for d in corpus['documents']:
    nums = [c['num'] for c in d['claims']]
    canceled = [tuple(x) for x in d.get('canceled', [])]
    explained = set()
    for a, b in canceled: explained.update(range(a, b + 1))
    gaps = [n for n in range(1, max(nums) + 1) if n not in nums] if nums else []
    unexplained = [g for g in gaps if g not in explained]
    unexplained_total += len(unexplained)
    rows.append({
        'pub_number': d['pub_number'], 'office': d['office'],
        'first': nums[0] if nums else None, 'last': nums[-1] if nums else None,
        'count': len(nums), 'canceled': canceled,
        'gaps': gaps, 'unexplained': unexplained,
        'contiguous': nums == list(range(nums[0], nums[0] + len(nums))) if nums else False,
    })

for r in rows:
    print(f"{r['pub_number']:16} {r['office']} first={r['first']:>3} last={r['last']:>3} n={r['count']:>3} "
          f"contiguous={r['contiguous']} canceled={r['canceled'] or '-'} unexplained={r['unexplained'] or '-'}")
print(f"\ndocuments {len(rows)}  claims {sum(r['count'] for r in rows)}  unexplained gaps {unexplained_total}")
json.dump(rows, open(os.path.join(base, 'out', 'audit.json'), 'w'), indent=1)
