import json,os
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
res=json.load(open(f'{base}/out/results.json'))
labels=[json.loads(l) for l in open(f'{base}/labels/labels.jsonl') if l.strip()]
byd={d['pub_number']:d for d in res['documents']}
def score(sel):
    out={}
    for check,key in (('antecedent_basis','antecedent_true_claims'),('dependencies','dependency_true_claims')):
        tp=fp=fn=pred=0; used=0
        for l in sel:
            if check=='antecedent_basis' and not l.get('antecedent_labelled',True): continue
            d=byd[l['pub_number']]; used+=1
            p={f['claim'] for f in d['faults'] if f['check']==check}
            t=set(l.get(key,[]))
            pred+=len(p); tp+=len(p&t); fp+=len(p-t); fn+=len(t-p)
        out[check]={'documents':used,'claims_labelled':sum(l['claims_labelled'] for l in sel if check!='antecedent_basis' or l.get('antecedent_labelled',True)),
            'predicted_claims':pred,'true_faulty_claims':tp+fn,'tp':tp,'fp':fp,'fn':fn,
            'precision':round(tp/(tp+fp),3) if tp+fp else None,
            'recall':round(tp/(tp+fn),3) if tp+fn else None}
    return out
first3=[l for l in labels if l['pub_number'] in ('US20230233760A1','US20160097022A1','EP2620173A1')]
result={'baseline_three_documents':score(first3),'all_labelled':score(labels),
        'terminology':{'predicted_claims':sum(1 for d in res['documents'] for f in d['faults'] if f['check']=='terminology'),
                       'precision':'2/2 flags verified by hand','recall':'not measured'},
        'support':{'status':'withdrawn','why':'at least one corpus description does not match the claimed subject matter, so the lexical proxy cannot be trusted'}}
json.dump(result,open(f'{base}/out/scores.json','w'),indent=1)
print(json.dumps(result,indent=1))
