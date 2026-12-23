"""Reproduce the before/after comparison in the README.

Runs the checker twice over the same corpus and labels: once with the bare-noun
introduction rule off (CI_BARE_INTRO=0) and once with it on (the default), and prints
the scored table for both. The tree is left in the default configuration.
"""
import json, os, subprocess, sys

base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
py = sys.executable

def run(env_extra):
    env = dict(os.environ, **env_extra)
    for step in ('src/checker.py', 'src/rewrite.py', 'src/evaluate.py'):
        subprocess.run([py, step], cwd=base, env=env, check=True,
                       stdout=subprocess.DEVNULL)
    return json.load(open(os.path.join(base, 'out', 'scores.json')))

off = run({'CI_BARE_INTRO': '0'})
on = run({})

rows = [('bare-noun rule off (CI_BARE_INTRO=0)', off['all_labelled']['antecedent_basis']),
        ('bare-noun rule on (default)', on['all_labelled']['antecedent_basis']),
        ('broken dependencies (default)', on['all_labelled']['dependencies'])]

hdr = f"{'configuration':38} {'docs':>4} {'claims':>6} {'faulty':>6} {'caught':>6} {'false':>5} {'missed':>6} {'prec':>6} {'rec':>6}"
print(hdr)
print('-' * len(hdr))
for name, m in rows:
    print(f"{name:38} {m['documents']:>4} {m['claims_labelled']:>6} {m['true_faulty_claims']:>6} "
          f"{m['tp']:>6} {m['fp']:>5} {m['fn']:>6} {m['precision']:>6} {m['recall']:>6}")
print('\nout/scores.json now holds the default configuration.')
