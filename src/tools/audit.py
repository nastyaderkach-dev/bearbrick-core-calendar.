import json,datetime as dt,collections,re
D=json.load(open('/tmp/full_data.json'));T=D['tasks'];P=dt.date.fromisoformat
L={l['id']:l for l in D['launches']}
def wk(d): return d-dt.timedelta(d.weekday())
print('== 1. Load per person per week (all tasks incl. monthly batch/SMM), non-grey; >32h flagged')
W=collections.defaultdict(float);WT=collections.defaultdict(list)
for t in T:
    if t['L'] and L.get(t['L'],{}).get('grey'): continue
    a,b=P(t['d']),P(t['e']);days=[a+dt.timedelta(i) for i in range((b-a).days+1) if (a+dt.timedelta(i)).weekday()<5] or [a]
    for p,h in (t['h'] or {}).items():
        for d in days: W[(p,wk(d))]+=h/len(days); 
        if h>=3: WT[(p,wk(days[0]))].append((round(h,1),t['t'][:55]))
for p in D['people']:
    xs=sorted([(round(h),w) for (pp,w),h in W.items() if pp==p],reverse=True)
    if not xs: continue
    avg=sum(h for h,_ in xs)/max(1,len(xs))
    print(f"  {p}: max {xs[0][0]}h ({xs[0][1]}), avg {avg:.0f}h/active wk; >32h: {[(str(w)[5:],h) for h,w in xs if h>32]}")
print('== 2. Medicom: send→reply, reply vs. next step, sends in closures')
cl=[(P(c['d']),P(c['e'])) for c in D['closures']]
mt=[t for t in T if 'mt' in t['f']]
inclos=[(t['d'],t['t'][:50]) for t in mt if any(a<=P(t['d'])<=b for a,b in cl)]
print('  sends in closures:',inclos)
rep=[t for t in T if 'mtok' in t['f']]
print('  sends',len(mt),'replies',len(rep))
print('== 3. Per-launch order checks')
def find(Lid,pat):
    r=[t for t in T if t['L']==Lid and re.search(pat,t['t'])]; return r
checks=[('Рекламні креативи дропу','Внутрішній апрув рекламних','creatives end <= internal approval'),
        # 16.12.2026: ad creatives do not go to Medicom; the page goes to Medicom on its own
        ('Внутрішній апрув рекламних','Фінальні файли рекламних','approval <= final files'),
        ('Переклад сторінки дропу','^У Medicom: сторінка','page translation end <= page MT send'),
        ('Фінальні файли рекламних','Завантажити оголошення дропу','final files end <= upload'),
        ('Завантажити оголошення дропу','QA реклами дропу','upload end <= QA'),
        ('QA реклами дропу','^Тизер','QA <= teaser/waitlist ads'),
        ('Збірка PDP','^QA 2','PDP build end <= QA2'),
        ('Медіаплан дропу','Бриф на рекламні','media plan <= brief'),
        ('Тексти реклами дропу','Рекламні креативи дропу','copy end <= creatives start')]
for l in D['launches']:
    if l['type']!='full' or not l['t0']: continue
    ts=[t for t in T if t['L']==l['id']]
    for a,b,lab in checks:
        A=[t for t in ts if re.search(a,t['t'])]; B=[t for t in ts if re.search(b,t['t'])]
        if not A or not B: print(f'  {l["id"]}: missing for {lab}', len(A),len(B)); continue
        # nearest B after A start
        Bs=sorted([P(x['d']) for x in B if P(x['d'])>=P(A[0]['d'])])
        if not Bs: print(f'  {l["id"]}: {lab}: no following step'); continue
        ea=P(A[0]['e'] if 'end' in lab else A[0]['d'])
        if ea>Bs[0]: print(f'  !! {l["id"]}: {lab}: {ea} > {Bs[0]}')
    # PDP live vs Medicom reply
    reps=sorted(P(t['d']) for t in ts if 'mtok' in t['f'])
    print(f"  {l['id']} T0 {l['t0']} grey={l.get('grey')}: MT replies {[str(r)[5:] for r in reps]}; last reply → T0 {(P(l['t0'])-reps[-1]).days if reps else '-'} д")
    pr=[t for t in ts if 'mtok' in t['f'] and 'PDP' in t['t']]
    ed=[t for t in ts if t['t'].startswith('Правки Medicom у рекламних')]
    if pr and ed and P(ed[0]['d'])<=P(pr[0]['d']): print('  !! edits start on/before Medicom PDP reply',l['id'],ed[0]['d'],pr[0]['d'])
print('== 4. Dev tasks inside code freezes')
fr=[(P(t['d']),P(t['e']),t['L']) for t in T if 'freeze' in t['f']]
for t in T:
    if 'dev' in t['f'] or (t['s'] in('cro','loc','site') and 'Розробник' in t['o'] and 'freeze' not in t['f'] and not t['L']):
        a,b=P(t['d']),P(t['e'])
        hit=[Lx for x,y,Lx in fr if not(b<x or a>y) and Lx!=t['L']]
        if hit: print('  ',t['d'],t['e'],t['t'][:60],hit)
print('== 5. Starts on weekend / 25.12 / 01.01 (excluding posts, holidays, launches)')
for t in T:
    d=P(t['d'])
    if t['k']=='hol' or 'launch' in t['f']: continue
    if d.weekday()>4 or (d.month,d.day) in((12,25),(1,1)):
        if not re.match('Пост SMM|Адвент|Публікація|Email|Лист|День народж|Ранній доступ|Останнє нагадування|Тизер|Reveal|Follow',t['t']): print('  ',t['d'],d.strftime('%a'),t['t'][:60],t['o'])
print('== 6. Recurring meetings/tasks during 24.12–01.01 and on 25.12 / 01.01')
for t in T:
    if 'weekly' in t['f'] and P(t['d']) in [P('2026-12-25'),P('2027-01-01'),P('2027-12-24'),P('2027-12-31')]: print('  ',t['d'],t['t'][:50])
print('== 7. Tasks without owners or hours, tbd count, decisions count')
no=[(t['d'],t['t'][:50]) for t in T if t['k']=='task' and not t['o']]
noh=[(t['d'],t['t'][:50],t['o']) for t in T if t['k']=='task' and t['o'] and not any(v for k,v in t['h'].items()) and not all(o in('Netpeak','Medicom','SMM') for o in t['o'])]
print('  no owner:',len(no),no[:5]); print('  owners but 0h (internal):',len(noh),noh[:8])
print('  tbd:',sum('tbd' in t['f'] for t in T),' decisions:',sum('decision' in t['f'] for t in T))
print('== 8. Duplicates (same title, same date)')
c=collections.Counter((t['d'],t['t']) for t in T); print('  ',[k for k,v in c.items() if v>1][:10])
print('== 9. Launch collisions (launch windows T-14..T+14 overlap) and launches on weekends/holidays')
fl=[l for l in D['launches'] if l['t0']]
for i,a in enumerate(fl):
    da=P(a['t0']); 
    if da.weekday()>4: print('  launch on weekend:',a['id'],a['t0'],da.strftime('%a'))
    for b in fl[i+1:]:
        if abs((P(b['t0'])-da).days)<21: print('  close launches:',a['id'],a['t0'],b['id'],b['t0'],abs((P(b['t0'])-da).days),'д')
print('== 10. Email sends per week >3')
em=collections.Counter(wk(P(t['d'])) for t in T if t['s']=='email' and re.match('Лист|Email|Розсилка|Ранній|Останнє|Тизер|Reveal',t['t']))
print('  ',[(str(w),n) for w,n in em.items() if n>3])
print('== 11. Past-due (before today) not marked done, and stuff due in next 10 days')
today=P(D['today']); print('  today',today)
for t in T:
    if t['k']=='task' and P(t['e'])<today: print('  past:',t['d'],t['t'][:50])
nx=[ (t['d'],t['t'][:60],t['o']) for t in T if t['k']=='task' and today<=P(t['d'])<=today+dt.timedelta(10) and 'weekly' not in t['f']]
for x in nx: print('  next10:',x)
