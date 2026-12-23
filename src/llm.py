"""Optional model layer. Off unless configured; nothing in the scored results uses it.

Environment:
  CLAIM_LLM_BASE_URL  e.g. https://api.groq.com/openai/v1  (OpenAI-compatible)
  CLAIM_LLM_MODEL     e.g. llama-3.3-70b-versatile
  CLAIM_LLM_API_KEY   the key
What it would add over the template rewrites:
  1. a real support judgement - whether the description supports the claim as a whole,
     not just whether each word appears;
  2. a rewritten claim sentence per finding, in the claim's own style, rather than the
     one-line instruction the templates give.
"""
import os,json,urllib.request
def configured(): return all(os.environ.get(k) for k in ('CLAIM_LLM_BASE_URL','CLAIM_LLM_MODEL','CLAIM_LLM_API_KEY'))
def rewrite(claim_text, finding, description_excerpt):
    if not configured(): raise RuntimeError('model layer not configured')
    body=json.dumps({'model':os.environ['CLAIM_LLM_MODEL'],'temperature':0,
        'messages':[{'role':'system','content':'You are a patent attorney. Suggest the smallest correct amendment to the claim. Return only the amended claim.'},
                    {'role':'user','content':f'CLAIM:\n{claim_text}\n\nFINDING: {finding["detail"]}\n\nDESCRIPTION EXCERPT:\n{description_excerpt[:6000]}'}]}).encode()
    req=urllib.request.Request(os.environ['CLAIM_LLM_BASE_URL'].rstrip('/')+'/chat/completions',data=body,
        headers={'Content-Type':'application/json','Authorization':'Bearer '+os.environ['CLAIM_LLM_API_KEY']})
    with urllib.request.urlopen(req,timeout=60) as r:
        return json.load(r)['choices'][0]['message']['content'].strip()
