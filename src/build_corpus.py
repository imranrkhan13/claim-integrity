import json,glob,re,os
US=['US20230233760A1','US20230076013A1','US20240234613A1','US20250127443A1','US20170263975A1',
    'US20220240916A1','US20190112047A1','US20210348000A1','US20180111086A1','US20240245337A1',
    'US20120207954A1','US20160097022A1']
EP=['EP4098178A1','EP4354523A1','EP4297141A1','EP4199347A1','EP4152441A1','EP4137464A1',
    'EP4049974A1','EP3821844A1','EP3786272A1','EP3379621A1','EP4059769A1','EP2620173A1']
def canceled_ranges(raws):
    out=[]
    for r in raws:
        m=re.match(r'^\s*(\d+)\s*-\s*(\d+)\s*\.?\s*\(cancel+ed\)', r, re.I)
        if m: out.append([int(m.group(1)),int(m.group(2))]); continue
        m2=re.match(r'^\s*(\d+)\s*\.?\s*\(cancel+ed\)', r, re.I)
        if m2: out.append([int(m2.group(1)),int(m2.group(1))])
    return out

def clean_claims(raws):
    out=[]
    for i,r in enumerate(raws,1):
        t=re.sub(r'\s+',' ',r).strip()
        if re.match(r'^\d+\s*-\s*\d+\s*\.?\s*\(cancel+ed\)',t,re.I): continue
        if re.match(r'^\d+\s*\.?\s*\(cancel+ed\)',t,re.I): continue
        m=re.match(r'^(\d+)\s*\.\s*',t)
        num=int(m.group(1)) if m else i
        if m: t=t[m.end():]
        out.append({'num':num,'text':t})
    # keep only well-formed sequential claims
    seen=set(); res=[]
    for c in out:
        if c['num'] in seen: continue
        seen.add(c['num']); res.append(c)
    return res
docs=[]; manifest=[]
for pn in US+EP:
    p=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'corpus','documents',f'doc_{pn}.json')
    d=json.load(open(p))
    claims=clean_claims(d['claims_raw'])
    if len(claims)<5: print('SKIP',pn,len(claims)); continue
    doc={'pub_number':pn,'office':'US' if pn.startswith('US') else 'EP','title':d['title'],
         'publication_date':d['publication_date'],'date_source':d.get('date_source',''),'application_number':d['application_number'],
         'assignee':d['assignee'],'abstract':d['abstract'],'claims':claims,
         'description':re.sub(r'\s+',' ',d['description']),
         'source_url':d['source_url'],'source':d['source'],
         'canceled':canceled_ranges(d['claims_raw'])}
    docs.append(doc)
    manifest.append({'pub_number':pn,'office':doc['office'],'title':doc['title'],
                     'publication_date':doc['publication_date'],'claims':len(claims),
                     'url':d['source_url'],'retrieved_at':'2026-12-23'})
json.dump({'documents':docs},open('corpus/corpus.json','w'),indent=1)
json.dump(manifest,open('corpus/manifest.json','w'),indent=1)
tot=sum(len(d['claims']) for d in docs)
print('docs',len(docs),'US',sum(1 for d in docs if d['office']=='US'),'EP',sum(1 for d in docs if d['office']=='EP'),'claims',tot)
for m in manifest: print(m['pub_number'],m['publication_date'],m['claims'],m['title'][:45])
