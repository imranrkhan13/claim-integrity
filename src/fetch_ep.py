import json, subprocess, re, os, time, datetime, sys
import xml.etree.ElementTree as ET
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'
os.makedirs('corpus/raw',exist_ok=True); os.makedirs('corpus/text',exist_ok=True)
cands=json.load(open('/tmp/ep_candidates.json'))
out={}
for pn,date in sorted(cands.items()):
    kind=pn[9:]           # A1 / A2
    num=pn[:9]            # EP1234567
    url=f'https://data.epo.org/publication-server/rest/v1.0/patents/{num}NWA1/document.xml'
    p=f'corpus/raw/{pn}.xml'
    if not os.path.exists(p) or os.path.getsize(p)<1000:
        for attempt in range(4):
            subprocess.run(['curl','-s','-m','60','-A',UA,'-o',p,url])
            if os.path.getsize(p)>1000: break
            time.sleep(6)
        time.sleep(2.5)
    try:
        raw=open(p,encoding='utf-8',errors='ignore').read()
    except Exception as e:
        print(pn,'read fail'); continue
    if '<ep-patent-document' not in raw:
        print(pn,'not xml',len(raw)); continue
    root=ET.fromstring(raw.encode())
    lang=root.get('lang')
    title=''.join(root.findtext('.//invention-title[@lang="EN"]') or root.findtext('.//invention-title') or '')
    claims=[]
    for i,cl in enumerate(root.findall('.//claims/claim'),1):
        parts=[t.text or '' for t in cl.iter('claim-text')]
        txt=re.sub(r'\s+',' ',' '.join(parts)).strip()
        num_attr=cl.get('id') or ''
        m=re.match(r'CLM-(\d+)',num_attr)
        claims.append({'num':int(m.group(1)) if m else i,'text':txt})
    desc=' '.join(re.sub(r'\s+',' ',p.text or '') for p in root.findall('.//description/p'))
    ab=' '.join(re.sub(r'\s+',' ',p.text or '') for p in root.findall('.//abstract/p'))
    out[pn]={'pub_number':pn,'lang':lang,'title':title,'publication_date':date,'abstract':ab,
             'claims':claims,'description':desc[:400000],
             'source_url':url,'source':'EPO publication server (official EP publication XML)',
             'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}
    print(f'{pn} lang={lang} claims={len(claims)} desc={len(desc)} {title[:50]}')
json.dump(out,open('corpus/ep_index.json','w'),indent=1)
