"""Build calendar-subscription feeds (.ics) from the full calendar export.
Usage: python3 gen_ics.py full_data.json out_dir [en]   (en: English feeds via i18n/en.json, for ics/en/)"""
import json, sys, os, datetime as dt

BASE = 'https://nastyaderkach-dev.github.io/bearbrick-core-calendar./'
SLUG = {'Настя': 'nastya', 'Влад': 'vlad', 'Олег': 'oleh', 'Джеймс': 'james', 'Саймон': 'simon', 'Марія': 'maria', 'Міна': 'mina',
        'SMM': 'smm', 'Юля': 'yulia', 'Нора': 'nora', 'Розробник': 'dev', 'Перекладач': 'translator', 'Netpeak': 'netpeak', 'Павло': 'pavlo'}
FL = {'mt': 'Medicom', 'closure': 'японські свята', 'late': 'запізнення', 'risk': 'ризик', 'conflict': 'конфлікт з фризом', 'est': 'орієнтовно',
      'tbd': 'уточнити', 'decision': 'рішення', 'budget': 'бюджет', 'booked': 'заброньований день', 'cond': 'якщо потрібно', 'freeze': 'код-фриз',
      'cutoff': 'дедлайн доставки'}

src, out = sys.argv[1], sys.argv[2]
EN = len(sys.argv) > 3 and sys.argv[3] == 'en'
if EN:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools'))
    from i18n_tr import Tr
    TR = Tr()
else:
    TR = lambda x: x
W = (lambda ua, en: en if EN else ua)
D = json.load(open(src))
os.makedirs(out, exist_ok=True)
grey = {l['id'] for l in D['launches'] if l.get('grey')}
lname = {l['id']: l['short'] for l in D['launches']}
stamp = dt.datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')


def esc(s):
    return s.replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')


def fold(line):
    b = line.encode('utf-8')
    if len(b) <= 75:
        return line
    parts, cur = [], b''
    for ch in line:
        c = ch.encode('utf-8')
        if len(cur) + len(c) > (75 if not parts else 74):
            parts.append(cur.decode('utf-8')); cur = b''
        cur += c
    parts.append(cur.decode('utf-8'))
    return '\r\n '.join(parts)


def event(t, person, link):
    d0 = dt.date.fromisoformat(t['d']); d1 = dt.date.fromisoformat(t['e']) + dt.timedelta(1)
    title = ('✓ ' if 'done' in t['f'] else '') + ('✉ ' if 'send' in t['f'] else '⏱ ' if 'dl' in t['f'] else '') + TR(t['t']) + (f" · {TR(lname.get(t['L'], ''))}" if t['L'] and lname.get(t['L']) and lname[t['L']] not in t['t'] else '')
    hrs = t['h'].get(person) if person else sum(t['h'].values())
    desc = [W('Хто: ', 'Who: ') + ', '.join(TR(o) for o in t['o']) if t['o'] else ''] + ([W('Години: ', 'Hours: ') + str(round(hrs, 1))] if hrs else [])
    fl = [TR(FL[f]) for f in t['f'] if f in FL]
    if fl: desc.append(W('Позначки: ', 'Flags: ') + ', '.join(fl))
    if t.get('n'): desc.append(TR(t['n']))
    desc.append(W('Календар: ', 'Calendar: ') + link)
    lines = ['BEGIN:VEVENT', f"UID:{t.get('id') or __import__('hashlib').md5((t['d']+t['t']).encode()).hexdigest()[:8]}@core-calendar", f'DTSTAMP:{stamp}', f"DTSTART;VALUE=DATE:{d0.strftime('%Y%m%d')}",
             f"DTEND;VALUE=DATE:{d1.strftime('%Y%m%d')}", 'SUMMARY:' + esc(title), 'DESCRIPTION:' + esc('\n'.join(x for x in desc if x)),
             'TRANSP:TRANSPARENT', 'END:VEVENT']
    return lines


def write(fname, name, tasks, person=None, anchor='#open'):
    link = BASE + ('?lang=en' if EN else '') + (f'#me-{SLUG[person]}' if person else anchor)
    L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//CORE calendar//' + W('UA', 'EN'), 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH',
         'X-WR-CALNAME:' + esc(name), 'X-WR-TIMEZONE:Europe/Kyiv', 'REFRESH-INTERVAL;VALUE=DURATION:PT6H', 'X-PUBLISHED-TTL:PT6H']
    for t in tasks:
        L += event(t, person, link)
    if person and person not in ('Medicom', 'Netpeak'):
        L += ['BEGIN:VEVENT', f'UID:friday-checkin-{SLUG[person]}@core-calendar', f'DTSTAMP:{stamp}',
              'DTSTART;TZID=Europe/Kyiv:20261218T160000', 'DTEND;TZID=Europe/Kyiv:20261218T161000', 'RRULE:FREQ=WEEKLY;BYDAY=FR;UNTIL=20280131T000000Z',
              'SUMMARY:' + esc(W('Відмітити виконане за тиждень у календарі CORE (2 хв)', 'Mark this week’s done tasks in the CORE calendar (2 min)')),
              'DESCRIPTION:' + esc(W('Відкрийте свій план і поставте галочки на зробленому. Якщо не зроблено — коментар або нова дата.\n', 'Open your plan and tick what’s done. If not done — a comment or a new date.\n') + link),
              'BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + esc(W('Відмітити виконане за тиждень', 'Mark this week’s done tasks')), 'TRIGGER:PT0M', 'END:VALARM', 'END:VEVENT']
    L.append('END:VCALENDAR')
    open(os.path.join(out, fname), 'w', encoding='utf-8', newline='').write('\r\n'.join(fold(x) for x in L) + '\r\n')
    return len(tasks)


T = [t for t in D['tasks'] if t['L'] not in grey]
# 13.12.2026: Nastya asked to keep these tasks in the calendar but hide them from her Google Calendar feed
HIDE = {'Настя': [('2026-12-14', 'Бриф Валентина'), ('2026-12-14', 'Google Ads: фінальна перевірка'), ('2026-12-14', 'Гайди до Валентина і LNY'),
                  ('2026-12-15', 'Літній колір: узгодити дроп'), ('2026-12-16', 'Project Brief «Літній колір»'), ('2026-12-17', 'Внутрішнє погодження пакета Валентин'),
                  ('2026-12-17', 'Email: Gift Edition ч.2'), ('2026-12-17', 'Згода на підписку при оформленні'), ('2026-12-18', 'Календар дропів на 3–6 місяців'),
                  ('2026-12-18', 'Майстер-шаблон листа від Netpeak'),
                  ('2026-12-14', 'Механіка пари'), ('2026-12-15', 'Бюджет реклами на січень'), ('2026-12-17', 'Бюджет реклами на січень')]}
HIDE = {}  # 16.12.2026: Nastya asked to show every action again
hidden = lambda p, t: any(t['d'] == d and t['t'].startswith(pre) for d, pre in HIDE.get(p, []))
n = {}
for p, sl in SLUG.items():
    mine = [t for t in T if p in t['o'] and t['k'] != 'hol' and not t['t'].startswith('Публікація посту') and not hidden(p, t)]
    n[sl] = write(f'{sl}.ics', f'CORE — {TR(p)}', mine, p)
    write(f'{sl}-key.ics', f'CORE — {TR(p)} ' + W('(без щотижневих)', '(no weekly tasks)'), [t for t in mine if 'weekly' not in t['f']], p)
key = [t for t in T if ('launch' in t['f'] or 'send' in t['f'] or t['k'] == 'ms' or 'mt' in t['f'] or 'mtok' in t['f'] or 'cutoff' in t['f'] or 'decision' in t['f'])]
n['team'] = write('team-key.ics', W('CORE — запуски, Medicom, дедлайни, рішення', 'CORE — launches, Medicom, deadlines, decisions'), key)
# 16.12.2026: the drops feed carries every action of every drop: its tasks, its ad budget steps and general tasks named after the drop
import re as _re
_ALIAS = {'val': r'Валентин', 'jun': r'Літн(ій|ього|ім) кол[іо]р', 'cny': r'CNY 2028', 'optB': r'Перевипуск', 'adv': r'[Аа]двент'}
_live = [l for l in D['launches'] if not l.get('grey') and l.get('t0')]
_rx = {l['id']: _re.compile(_ALIAS.get(l['id'], _re.escape(l['short']))) for l in _live}
def _drop_of(t):
    if t['L'] in _rx: return True
    return not t['L'] and t['k'] != 'hol' and any(r.search(t['t']) for r in _rx.values())
drops = [t for t in T if _drop_of(t)]
n['drops'] = write('drops-key.ics', W('CORE — дропи: усі дії (✉ розсилки, ⏱ дедлайни)', 'CORE — drops: every action (✉ emails, ⏱ deadlines)'), drops, anchor='#launches')
if EN and TR.miss: print('untranslated', len(TR.miss), sorted(TR.miss)[:10])
print(n)
