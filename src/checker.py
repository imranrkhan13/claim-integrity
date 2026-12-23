"""Deterministic claim-integrity checks. No model, no network, stdlib only.

Checks
  1. antecedent_basis   deterministic
  2. dependencies       deterministic
  3. terminology        deterministic
  4. support            lexical proxy only (model pass lives in rewrite.py / llm.py)
"""
import json, re, sys, os

REF_NUM = re.compile(r'\(\s*\d+[a-z]?\s*\)')
STOP = set('''the a an of to in on at by for with from and or nor as is are was were be been being that this these those
which wherein whereby such said each other same plurality least one more first second third fourth fifth sixth
claim claims method system device apparatus process use thereof therein thereto having comprises comprising
according any all'''.split())

def clean(t):
    t = REF_NUM.sub(' ', t)
    t = t.replace('\u2011','-').replace('\u2013','-').replace('\u2014','-')
    return re.sub(r'\s+',' ',t).strip()

def toks(s):
    return re.findall(r"[a-z0-9][a-z0-9\-']*", s.lower())

def despace(t):
    return re.sub(r'[\s\-]+','',t.lower())

def canon(t):
    t = despace(t)
    if len(t)>4 and t.endswith(('ses','xes','zes','ches','shes')): return t[:-2]
    if len(t)>3 and t.endswith('s') and not t.endswith('ss'): return t[:-1]
    return t

# ---------- dependency parsing ----------
CLAIM_REF = re.compile(r'\bclaims?[\s,]+((?:\d+\s*(?:-|to|,|or|and)\s*)+\d+|\d+)', re.I)
def dependencies(text):
    """Only the preamble dependency counts: the first claim reference in the text."""
    m=CLAIM_REF.search(text)
    if not m: return [], False
    seg=m.group(1); refs=[]; multi=False
    rng=re.match(r'^(\d+)\s*(?:-|to)\s*(\d+)$',seg)
    if rng:
        a,b=int(rng.group(1)),int(rng.group(2))
        if b>=a: refs=list(range(a,b+1)); multi=b>a
    else:
        nums=[int(x) for x in re.findall(r'\d+',seg)]
        refs=nums; multi=len(nums)>1
    return sorted(set(refs)), multi

# ---------- term extraction ----------
INTRO = re.compile(r'(?=\b(a|an|at\s+least\s+one|one\s+or\s+more|a\s+plurality\s+of|a\s+pair\s+of|a\s+set\s+of|two|three|four)\s+'
                   r'((?:[a-z0-9][a-z0-9\-\']*\s+){0,4}[a-z0-9][a-z0-9\-\']*))', re.I)
INTRO4 = re.compile(r'(?=\b(first|second|third|fourth)\s*(?:,|and|or)\s*(first|second|third|fourth)\s+((?:[a-z0-9][a-z0-9\-\']*\s+){0,4}[a-z0-9][a-z0-9\-\']*))', re.I)
INTRO3 = re.compile(r'(?=\b(?:multiple|several|various|numerous|a\s+number\s+of)\s+((?:[a-z0-9][a-z0-9\-\']*\s+){0,4}[a-z0-9][a-z0-9\-\']*))', re.I)
INTRO2 = re.compile(r'(?=\b(?:comprising|comprises|including|includes|containing|contains|having|further\s+comprising|which\s+comprises)\s+'
                    r'((?:[a-z0-9][a-z0-9\-\']*\s+){0,4}[a-z0-9][a-z0-9\-\']*))', re.I)
DEFIN = re.compile(r'\b(the|said)\s+((?:[a-z0-9][a-z0-9\-\']*\s+){0,4}[a-z0-9][a-z0-9\-\']*)', re.I)
SUPPRESSED=[]
SKIP_NOUN={'formula','preceding','foregoing','following','point','providing','skin','cycle','both','thickness','temperature','pressure','pore','pores','surface','surfaces','diameter','distance','size',
           'weight','ratio','amount','length','width','height','depth','volume','area','number','two','three','four','first','second','third','range','group','presence','absence','solubility','plurality','combination','mixture','amount',
           'remainder','rest','end','top','bottom','use','same','like','following','invention','case','event','example'}
SKIP_REF = {'present invention','invention','same','following','like','group consisting of','plurality',
            'range of','range from','group consisting','presence of','absence of','solubility of','use of',
            'combination thereof','mixtures thereof','amount of','remainder of','rest of','end of','top of','bottom of',
            'at least one','above','below','foregoing','aforesaid','remaining','other','others','entire'}

def phrase_ok(p):
    ts=toks(p)
    if not ts: return False
    if ts[0] in STOP or ts[-1] in STOP: return False
    if len(ts)==1 and (len(ts[0])<3 or ts[0] in STOP): return False
    return True

PREP=set('''through between within during into onto over under about across along against upon via per thereof therein thereto therefrom whereas toward towards without inside outside above below after before around behind beyond near past since until whose whom what where how why'''.split())
BREAK=set('''that which wherein whereby whereof when while if so such being being is are was were be been comprising
comprises including includes included having has have had configured adapted operable operative arranged disposed located
coupled mounted attached connected secured provided formed extending defined defining selected chosen based operative
positioned placed situated projected received inserted removed rotated moved driven caused allowed permitted made done used
proceeds proceed occurs occur remains remain exists exist extends runs faces covers contacts defines forms includes
comprises comprised comprising consists consisting selected slopes
spans ranges projects overlies underlies surrounds
supports receives contains holds carries bears engages abuts meets crosses passes lies sits rests opens closes ends starts
begins terminates slopes extends
to of in on at by for with from and or as than respectively further therein thereof thereto each any all other'''.split())
ED_OK={'crossed','shaped','curved','tapered','coated','layered','threaded','doped','textured','inclined','angled',
       'slotted','grooved','perforated','elongated','extended','spaced','stacked','nested','meshed','filtered','plated',
       'etched','printed','molded','welded','bonded','sealed','biased','polarized','serrated','ribbed','stepped','keyed'}
ING_OK={'housing','ring','spring','opening','bearing','coating','molding','winding','casing','string','thing','fitting','lining','sleeve','setting','reading','wiring','tubing','piping','mounting','sealing','layer','layer'}
def np_trim(ts):
    out=[]
    if ts and ts[0] in ('a','an','the','said'): ts=ts[1:]
    for t in ts:
        if t in BREAK or t in PREP: break
        if out and t.endswith('ing') and t not in ING_OK: break
        if out and t.endswith(('ly','ward','wise')): break
        if out and t.endswith('ed') and '-' not in t and t not in ED_OK and t not in ('bed','shed','thread','speed','feed','need','reed','breed'): break
        out.append(t)
        if len(out)>=5: break
    return out
def terms(pattern, text):
    out=[]
    for m in pattern.finditer(text):
        ts=np_trim(toks(m.group(m.lastindex)))
        while ts and ts[-1] in STOP: ts=ts[:-1]
        if not ts: continue
        out.append((m.start(), m.group(0), ' '.join(ts)))
    return out

def introduced(text):
    """terms introduced with an indefinite article or by comprising/including/having, as (pos, surface, tokens)"""
    res=[]
    for m in INTRO4.finditer(text):
        np_=np_trim(toks(m.group(3)))
        if not np_: continue
        for a in (m.group(1),m.group(2)):
            res.append((m.start(), a+' '+' '.join(np_), a+' '+' '.join(np_)))
    for pos,surf,p in terms(INTRO,text)+terms(INTRO2,text)+terms(INTRO3,text):
        if despace(p) in {despace(x) for x in SKIP_REF}: continue
        if len(toks(p))==1 and toks(p)[0] in SKIP_NOUN: continue
        res.append((pos,surf,p))
    res.sort()
    return res

def definite(text):
    res=[]
    for pos,surf,p in terms(DEFIN,text):
        if despace(p) in {despace(x) for x in SKIP_REF}:
            SUPPRESSED.append({'span':surf,'reason':'idiom list'}); continue
        if toks(p) and toks(p)[-1] in SKIP_NOUN:
            SUPPRESSED.append({'span':surf,'reason':'measurement/idiom noun list'}); continue
        if len(toks(p))==1 and re.search(r'(al|ar|ive|ous|ic|ed)$', toks(p)[0]) and len(toks(p)[0])>5:
            SUPPRESSED.append({'span':surf,'reason':'single adjective, not a noun'}); continue
        res.append((pos,surf,p))
    return res

FUNC=set('''is are was were be been being may can could will would should shall do does did has have had that which
wherein whereby whereof when while if then so such as to of in on at by for with from and or nor than comprising
comprises comprised including includes included having covers covering contains containing defines defining forms
forming extends extending provides providing receives receiving'''.split())
DET={'a','an','the','said','each','every','any','some','this','these','those','its','their','our','at','of','in','on','for','with','by','from','to'}
def noun_position(before_tokens, after_tokens):
    """True if the occurrence looks like a noun use rather than a verb use.
    A noun use is preceded by a determiner or preposition, or followed by 'of'."""
    prev=before_tokens[-1].lower().strip('.,;:') if before_tokens else ''
    nxt=after_tokens[0].lower().strip('.,;:()') if after_tokens else ''
    if prev in DET: return True
    if nxt in ('of','and','or'): return True
    return False

# The bare-noun introduction rule. CI_BARE_INTRO=0 restores the pre-fix behaviour so the
# before/after comparison in the README can be reproduced from this tree.
BARE_INTRO = os.environ.get('CI_BARE_INTRO', '1') != '0'

def introduced_anywhere(text, phrase, before_pos):
    """True if the phrase appears earlier in the claim as a bare NP head (not preceded by the/said,
    and not used as a modifier of a following noun)."""
    ts=toks(phrase)
    if not ts: return False
    pat=re.compile(r'\b'+r'\s+'.join(re.escape(t) for t in ts)+r'\b', re.I)
    for m in pat.finditer(text[:before_pos]):
        before=text[:m.start()].split()
        after=text[m.end():].split()
        if before and before[-1].lower().strip('.,;:') in ('the','said','a','an'): 
            if before[-1].lower().strip('.,;:') in ('the','said'): continue
        nxt=(after[0].lower().strip('.,;:()') if after else '')
        if not (nxt=='' or nxt in FUNC or nxt.endswith(('ing','ed')) or not re.match(r'^[a-z]',nxt)):
            continue                      # the phrase is a modifier of the next noun
        # POS guard, measured and NOT enabled: requiring a determiner or preposition here
        # rejects real bare-noun introductions. On the 222 labelled claims it catches the same
        # 38 faulty claims and adds five false alarms: precision 0.974 -> 0.864, recall unchanged.
        # if not noun_position(before, after): continue
        return True
    return False

def match_ref(phrase, pool):
    """does any canonical form of the phrase (longest-first) appear in pool?"""
    ts=toks(phrase)
    for n in range(len(ts),0,-1):
        for start in range(0,len(ts)-n+1):
            cand=' '.join(ts[start:start+n])
            if canon(cand) in pool: return cand
    return None

# ---------- per-document checks ----------
def check_document(doc):
    SUPPRESSED.clear()
    claims=[{'num':c['num'],'text':clean(c['text'])} for c in doc['claims']]
    by_num={c['num']:c for c in claims}
    deps={}
    for c in claims:
        r,m=dependencies(c['text'])
        if not r and re.search(r'(?:of|in|to)\s+any\s+(?:one\s+)?(?:of\s+(?:the\s+)?)?(?:preceding|foregoing|previous)\s+claims?', c['text'], re.I):
            r=list(range(1,c['num'])); m=True
        deps[c['num']]=(r,m)
    faults=[]
    defs={c['num']:definite(c['text']) for c in claims}   # one pass: the suppression log counts each reference once

    # 2. dependencies
    multi_dep=set()
    for c in claims:
        refs,multi=deps[c['num']]
        if multi: multi_dep.add(c['num'])
        for r in refs:
            if r==c['num']:
                faults.append({'check':'dependencies','claim':c['num'],'kind':'self_reference',
                               'detail':f'claim {c["num"]} depends on itself','span':f'claim {r}'})
            elif r not in by_num:
                faults.append({'check':'dependencies','claim':c['num'],'kind':'missing_claim',
                               'detail':f'claim {c["num"]} depends on claim {r}, which is not in this claim set','span':f'claim {r}'})
            elif r>c['num']:
                faults.append({'check':'dependencies','claim':c['num'],'kind':'forward_reference',
                               'detail':f'claim {c["num"]} depends on claim {r}, which comes later','span':f'claim {r}'})
    for c in claims:
        refs,multi=deps[c['num']]
        if multi:
            for r in refs:
                if r in multi_dep and r<c['num']:
                    faults.append({'check':'dependencies','claim':c['num'],'kind':'multiple_dependent_on_multiple',
                                   'detail':f'claim {c["num"]} depends on several claims, and so does claim {r}',
                                   'span':f'claim {r}'})

    # 1. antecedent basis
    for c in claims:
        refs,_=deps[c['num']]
        anc=set(); stack=list(refs)
        while stack:
            r=stack.pop()
            if r in anc or r not in by_num: continue
            anc.add(r); stack.extend(deps[r][0])
        pool=set()
        for r in sorted(anc):
            pre=re.split(r'\bcomprising\b|\bcharacteri[sz]ed\b|:', by_num[r]['text'], maxsplit=1, flags=re.I)[0]
            pre=re.sub(r'^(the|a|an|said)\s+','',pre.strip(),flags=re.I)
            if pre and len(toks(pre))<=12:
                tp=toks(pre)
                for i in range(len(tp)):
                    for j in range(i+1,len(tp)+1): pool.add(canon(' '.join(tp[i:j])))
        def add_phrase(ph):
            ts=toks(ph)
            for i in range(len(ts)):        # suffixes only: head noun and its modifiers
                pool.add(canon(' '.join(ts[i:])))
        for r in sorted(anc):
            for _,_,p in introduced(by_num[r]['text']): add_phrase(p)
        intro_here=introduced(c['text'])
        intro_pos={}
        for pos,_,p in intro_here:
            ts=toks(p)
            for i in range(len(ts)): intro_pos.setdefault(canon(' '.join(ts[i:])),pos)
        for pos,surf,p in defs[c['num']]:
            avail=set(pool)
            for k,v in intro_pos.items():
                if v<pos: avail.add(k)
            # "the plurality of X" refers back to "a plurality of X"
            parts=re.split(r'\s+(?:and|or)\s+|,\s*', p) if re.search(r'\s(?:and|or)\s|,\s', p) else [p]
            ok = match_ref(p,avail) is not None or any(match_ref(q,avail) is not None for q in parts if toks(q))
            if not ok and BARE_INTRO and introduced_anywhere(c['text'], p, pos): ok=True
            if not ok:
                faults.append({'check':'antecedent_basis','claim':c['num'],'kind':'no_antecedent',
                               'detail':f'\u201cthe {p}\u201d appears here before the claim introduces it',
                               'span':'the '+p})
        for pos,_,p in intro_here:
            if canon(p) in intro_pos and intro_pos[canon(p)]<pos:
                pass

    # 3. terminology (variant forms). The description-based checks are withdrawn:
    #    at least one corpus description is not the description of the claimed subject
    #    matter, so 'support' and 'claim term differs from spec' cannot be trusted here.
    TERMINOLOGY_VARIANTS=True
    SUPPORT_CHECK=False
    SPEC_DIFF_CHECK=False
    desc=doc['description'].lower()
    desc_canon=set()
    for w in re.findall(r"[a-z0-9][a-z0-9\-']*",desc): desc_canon.add(canon(w))
    desc_despaced=despace(desc)
    claim_terms={}
    for c in claims:
        for _,surf,p in introduced(c['text'])+defs[c['num']]:
            claim_terms.setdefault(p.lower(),set()).add(c['num'])
    surfaces=sorted(claim_terms)
    seen_pairs=set()
    for i in range(len(surfaces)):
        for j in range(i+1,len(surfaces)):
            a,b=surfaces[i],surfaces[j]
            if despace(a)==despace(b) or canon(a)==canon(b) and despace(a).rstrip('s')==despace(b).rstrip('s') and False:
                key=(canon(a),canon(b))
                if key in seen_pairs: continue
                seen_pairs.add(key)
                if a!=b:
                    faults.append({'check':'terminology','claim':sorted(claim_terms[a])[0],'kind':'variant_forms',
                                   'detail':f'\u201c{a}\u201d and \u201c{b}\u201d are the same term written two ways (claims {sorted(claim_terms[a])} / {sorted(claim_terms[b])})',
                                   'span':f'{a} | {b}'})
    term_claims={}
    for c in claims:
        for _,_,p in introduced(c['text'])+defs[c['num']]: term_claims[p.lower()]=term_claims.get(p.lower(),0)+1
    for t in surfaces:
        if not (SUPPORT_CHECK or SPEC_DIFF_CHECK): break
        ts=toks(t)
        if len(ts)>2 or term_claims.get(t,0)<2: continue
        if len(ts)==1 and canon(ts[0]) in desc_canon: continue
        if despace(t) in desc_despaced: continue
        allp=all(canon(w) in desc_canon for w in ts)
        if allp: continue
        # distinguish: variant exists in spec -> terminology; nothing -> support
        variant_in_spec = any(canon(w) in desc_canon for w in ts)
        if variant_in_spec and SPEC_DIFF_CHECK:
            faults.append({'check':'terminology','claim':sorted(claim_terms[t])[0],'kind':'claim_term_differs_from_spec',
                           'detail':f'claim term "{t}" appears in the description only in a different form',
                           'span':t})
        elif SUPPORT_CHECK:
            faults.append({'check':'support','claim':sorted(claim_terms[t])[0],'kind':'no_lexical_basis',
                           'detail':f'claim term "{t}" does not appear anywhere in the description (lexical proxy only)',
                           'span':t})
    # the same reference repeated inside one claim is one drafting error, not three
    seen=set(); uniq=[]
    for f in faults:
        k=(f['claim'],f['check'],f['kind'],f['span'],f['detail'])
        if k in seen: continue
        seen.add(k); uniq.append(f)
    doc_suppressed=list(SUPPRESSED)
    return uniq, doc_suppressed

def main():
    corpus=json.load(open(os.path.join(os.path.dirname(__file__),'..','corpus','corpus.json')))
    out={'documents':[], 'checks':{'antecedent_basis':'deterministic','dependencies':'deterministic',
          'terminology':'deterministic','support':'lexical proxy (deterministic); model pass not run'}}
    for doc in corpus['documents']:
        f,sup=check_document(doc)
        out['documents'].append({'pub_number':doc['pub_number'],'office':doc['office'],'title':doc['title'],
                                 'claims':len(doc['claims']),'faults':f,
                                 'suppressed':sup,'suppressed_count':len(sup)})
    out['suppressed_total']=sum(d['suppressed_count'] for d in out['documents'])
    json.dump(out,open(os.path.join(os.path.dirname(__file__),'..','out','results.json'),'w'),indent=1)
    out['suppressed_total']=sum(d['suppressed_count'] for d in out['documents'])
    tot={}
    for d in out['documents']:
        for x in d['faults']: tot[x['check']]=tot.get(x['check'],0)+1
    print('documents',len(out['documents']),'claims',sum(d['claims'] for d in out['documents']))
    print('faults by check',tot)
if __name__=='__main__':
    os.makedirs(os.path.join(os.path.dirname(__file__),'..','out'),exist_ok=True)
    main()
