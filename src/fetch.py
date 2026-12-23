import json, subprocess, re, os, sys, time, datetime
from bs4 import BeautifulSoup
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'
RAW='corpus/raw'; TXT='corpus/text'
os.makedirs(RAW,exist_ok=True); os.makedirs(TXT,exist_ok=True)

def fetch(pn):
    url=f'https://patents.google.com/patent/{pn}/en'
    r=subprocess.run(['curl','-s','-m','60','-A',UA,url],capture_output=True,text=True)
    return url, r.stdout

def txt(el):
    return re.sub(r'\s+',' ',el.get_text(' ',strip=True)).strip()

def extract(pn, html, url):
    s=BeautifulSoup(html,'html.parser')
    def meta(name):
        m=s.find('meta',attrs={'name':name})
        return m['content'].strip() if m and m.get('content') else ''
    def norm(t):
        t=re.sub(r'\s+',' ',t).strip()
        t=re.sub(r'\s+([,;:.\?\)])',r'\1',t)
        t=re.sub(r'\(\s+',r'(',t)
        t=re.sub(r'(\d)\s+\.',r'\1.',t)
        return t
    title=meta('DC.title')
    pub=meta('citation_patent_publication_number').replace(':','')
    ttag=s.find('time',attrs={'itemprop':'publicationDate'})
    date=(ttag.get('datetime') if ttag and ttag.get('datetime') else '') or meta('citation_patent_publication_date') or meta('DC.date')
    appno=meta('citation_patent_application_number')
    inventors=[m['content'] for m in s.find_all('meta',attrs={'name':'DC.contributor'}) if m.get('content')]
    assignee=meta('DC.rights') or ''
    abstract=''
    sec=s.find('section',attrs={'itemprop':'abstract'})
    if sec: abstract=txt(sec)
    # claims
    claims=[]
    csec=s.find('section',attrs={'itemprop':'claims'})
    if csec:
        for div in csec.find_all('div',class_='claim'):
            if div.find('div',class_='claim'): continue
            parts=[norm(d.get_text(' ')) for d in div.find_all('div',class_='claim-text')]
            body=norm(' '.join(p for p in parts if p))
            if not body: continue
            num=div.get('num') or ''
            m=re.match(r'^(\d+)\.',body)
            if m: num=m.group(1)
            claims.append({'num':int(num) if str(num).isdigit() else None,'text':body})
    # description
    desc=[]
    dsec=s.find('section',attrs={'itemprop':'description'})
    if dsec:
        for p in dsec.find_all(['p','div'],recursive=True):
            if p.name=='div' and 'description-line' not in (p.get('class') or []) and p.find('p'): continue
            t=norm(p.get_text(' '))
            if len(t)>40: desc.append(t)
    desc='\n'.join(dict.fromkeys(desc))[:400000]
    cpc=[m['content'] for m in s.find_all('meta',attrs={'name':'DC.subject'}) if m.get('content')]
    return {'pub_number':pub or pn,'title':title,'publication_date':date,'application_number':appno,
            'inventors':inventors[:6],'assignee':assignee,'abstract':abstract,
            'claims':claims,'description':desc,'cpc':cpc[:8],
            'source_url':url,'source':'Google Patents (full text, /en translation where applicable)',
            'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}

if __name__=='__main__':
    for pn in sys.argv[1:]:
        url,html=fetch(pn)
        open(f'{RAW}/{pn}.html','w').write(html)
        d=extract(pn,html,url)
        json.dump(d,open(f'{TXT}/{pn}.json','w'),indent=1)
        print(pn,'| claims',len(d['claims']),'| desc chars',len(d['description']),'|',d['title'][:60],'|',d['publication_date'])
        time.sleep(1.0)
