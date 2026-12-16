"""Rebuild the Google Calendar feeds (ics/, ics/en/) with what the team does on the site.

Runs hourly in GitHub Actions (.github/workflows/live-ics.yml) and can be run by hand:
    python3 src/tools/live_ics.py
It reads the task snapshot ics_src/full_data.json (written by the normal build), fetches the
shared status table (the same public JSON the site reads), then:
  * adds the tasks people created with «+ Додати свою задачу» (stored as «#task {...}» comments),
  * applies «#del» (deleted) and the latest edit of each such task,
  * marks tasks ticked as done, so the event title starts with «✓».
The status table and its Apps Script are only read, never changed.
"""
import json, os, re, subprocess, sys, tempfile, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SNAP = os.path.join(ROOT, 'ics_src', 'full_data.json')
html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
m = re.search(r"const SYNC_URL='([^']+)'", html)
D = json.load(open(SNAP, encoding='utf-8'))

sync = {'statuses': {}, 'comments': {}}
if os.environ.get('LIVE_SYNC_FILE'):  # local test without network
    sync = json.load(open(os.environ['LIVE_SYNC_FILE'], encoding='utf-8'))
elif m:
    try:
        with urllib.request.urlopen(m.group(1), timeout=60) as r:
            sync = json.loads(r.read().decode('utf-8'))
    except Exception as e:  # no table: build the feeds from the snapshot alone
        print('status table not reachable:', e)
st, cm = sync.get('statuses') or {}, sync.get('comments') or {}

ISO = re.compile(r'^\d{4}-\d\d-\d\d$')
people = set(D['people'])
streams = {s[0] for s in D['streams']}
launch_ids = {l['id'] for l in D['launches']}
added = 0
for tid, cms in cm.items():
    if not tid.startswith('u:'):
        continue
    last = None
    for c in cms or []:
        s = str((c or {}).get('text') or '')
        if s.startswith('#del'):
            last = None
        elif s.startswith('#task'):
            try:
                last = json.loads(s[5:].split('\n')[0])
            except Exception:
                pass
    if not last or not last.get('t') or not ISO.match(str(last.get('d', ''))) or last.get('o') not in people:
        continue
    e = last['e'] if ISO.match(str(last.get('e', ''))) and last['e'] >= last['d'] else last['d']
    o = last['o']
    D['tasks'].append({'id': tid.replace(':', '-'), 'd': last['d'], 'e': e, 't': str(last['t'])[:200],
                       's': last.get('s') if last.get('s') in streams else 'drop', 'o': [o],
                       'h': {o: max(0, min(200, float(last.get('h') or 0)))},
                       'L': last.get('L') if last.get('L') in launch_ids else '', 'n': str(last.get('n') or '')[:500],
                       'f': ['user'], 'k': 'task'})
    added += 1
fact = 0
for t in D['tasks']:
    tid = t.get('id') or ''
    if not tid: continue
    last = None
    for c in cm.get(tid) or []:
        m = re.match(r'^#fact (\d{4}-\d\d-\d\d|-)', str((c or {}).get('text') or ''))
        if m: last = None if m.group(1) == '-' else m.group(1)
    if last:
        t['t'] = t['t'] + f" · факт {last[8:10]}.{last[5:7]}"; fact += 1
print(f'actual dates: {fact}')
done = 0
for t in D['tasks']:
    tid = t.get('id') or ''
    k = tid if not tid.startswith('u-') else 'u:' + tid[2:]
    if (st.get(k) or {}).get('s') == 'done' and 'done' not in t['f']:
        t['f'] = t['f'] + ['done']
        done += 1
print(f'team tasks added: {added}, done: {done}')

with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
    json.dump(D, f, ensure_ascii=False)
gen = os.path.join(ROOT, 'src', 'gen_ics.py')
for args in (['ics'], ['ics/en', 'en']):
    subprocess.run([sys.executable, gen, f.name, *args], check=True, cwd=ROOT)
os.unlink(f.name)
