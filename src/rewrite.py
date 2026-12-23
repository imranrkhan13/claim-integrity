"""Suggested rewrites for each finding. Templates by default; llm.py can replace them."""
import json,os
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL={
 ('antecedent_basis','no_antecedent'):'Introduce the term at its first use in this claim, e.g. "{art} {term} ...", or point the reference at the term as it was introduced.',
 ('dependencies','missing_claim'):'Correct the dependency to a claim that exists in this claim set, or restore the cancelled claim.',
 ('dependencies','self_reference'):'The claim cannot depend on itself; point the dependency at an earlier claim.',
 ('dependencies','forward_reference'):'A claim may only depend on an earlier claim; renumber or reverse the dependency.',
 ('dependencies','multiple_dependent_on_multiple'):'A multiple dependent claim may not refer to another multiple dependent claim. Either make this claim single-dependent, or rewrite the referenced claim as a single dependency.',
 ('terminology','variant_forms'):'Use one form of the term throughout the claims.',
 ('terminology','claim_term_differs_from_spec'):'Use the wording the description uses, or amend the description to use the claim wording.',
 ('support','no_lexical_basis'):'Add the term to the description with the support the claim needs, or remove it from the claim.',
}
def article(word):
    w=word.strip().lower()
    if not w: return 'a'
    if w.startswith(('hour','honest','honour','honor')): return 'an'
    if w[0] in 'aeiou':
        if w.startswith(('uni','use','user','usu','eu','one')): return 'a'
        return 'an'
    return 'a'

def suggest(f):
    t=TPL.get((f['check'],f['kind']),'Review this finding.')
    term=(f.get('span') or '').replace('the ','').strip()
    return t.format(term=term, art=article(term))
def main():
    r=json.load(open(f'{base}/out/results.json'))
    n=0
    for d in r['documents']:
        for f in d['faults']:
            f['suggestion']=suggest(f); f['suggestion_source']='template'; n+=1
    r['notes']='Suggestions are shown to a person; nothing is edited automatically.'
    json.dump(r,open(f'{base}/out/results.json','w'),indent=1)
    print('suggestions',n)
if __name__=='__main__': main()
