import json, subprocess, urllib.parse, re, time, sys
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'
def get(url):
    r=subprocess.run(['curl','-s','-m','40','-A',UA,url],capture_output=True,text=True)
    return r.stdout
queries=[
 '"wearable sensor"','"battery management system"','"infusion pump"','"antenna array"',
 '"autonomous vehicle" lidar','"photovoltaic module"','"heat pump" refrigerant','"sewage treatment"',
 '"microfluidic device"','"solid electrolyte" battery','"surgical instrument"','"drone" propeller',
 '"coating composition" epoxy','"catalyst" zeolite','"electrocardiogram" electrode','"gene therapy" vector',
 '"wind turbine" blade','"3D printing" nozzle','"packaging laminate"','"detergent composition" enzyme',
]
ids=[]
for q in queries:
    u='https://patents.google.com/xhr/query?url='+urllib.parse.quote('q='+q)
    t=get(u)
    try: d=json.loads(t)
    except Exception: print('parse fail',q,file=sys.stderr); continue
    for cl in d['results']['cluster']:
        for r in cl['result']:
            ids.append((q,r['id'].split('/')[1]))
    time.sleep(0.6)
us=[(q,i) for q,i in ids if re.match(r'US20\d{9}A1$',i)]
ep=[(q,i) for q,i in ids if re.match(r'EP\d{7}A1$',i)]
def dedup(x):
    seen={};out=[]
    for q,i in x:
        if i not in seen: seen[i]=1; out.append((q,i))
    return out
us=dedup(us); ep=dedup(ep)
json.dump({'us':us,'ep':ep},open('corpus/candidates.json','w'),indent=1)
print('us',len(us),'ep',len(ep))
print(us[:6]); print(ep[:6])
