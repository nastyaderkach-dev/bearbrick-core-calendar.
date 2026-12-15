"""Which task/launch texts have no English yet (fast, no browser). Usage: python3 src/tools/i18n_check.py /tmp/full_data.json
For texts of the page itself run src/tools/i18n_harvest.py (needs the page served on :8765). Add missing keys to i18n/en.json:
key = Ukrainian text with every number as # and every month name as @; value = English with # / @ in the same order (or {1},{2} for numbers)."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from i18n_tr import Tr
tr = Tr(); D = json.load(open(sys.argv[1] if len(sys.argv) > 1 else '/tmp/full_data.json'))
for t in D['tasks']:
    tr(t['t']); tr(t.get('n') or '')
for l in D['launches']:
    for k in ('name', 'short', 'note', 'risk', 'mk'): tr(l.get(k) or '')
for s in D['streams']: tr(s[1])
for p in D['people']: tr(p)
print('untranslated:', len(tr.miss))
for k in sorted(tr.miss): print('  ', k)
