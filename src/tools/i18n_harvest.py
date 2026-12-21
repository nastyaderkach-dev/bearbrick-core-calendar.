"""Collect every Ukrainian text the page shows in EN mode that i18n/en.json does not translate yet.
Run with the page served on :8765. Writes /tmp/i18n_missing.json (keys: text with numbers as #)."""
import asyncio, json, sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src = open(os.path.join(ROOT, 'index.html')).read()
A = 'buildCycle();buildSMM();buildBudget();'
assert src.count(A) == 1
open(os.path.join(ROOT, 'zz_i18n.html'), 'w').write(src.replace(A, A + 'window.__H={get NW(){return NW},state,render:()=>render(),openTP:i=>openTP(i),openAdd:m=>openAdd(m)};'))
from playwright.async_api import async_playwright
SLUGS = ['nastya','vlad','oleh','james','simon','maria','mina','smm','yulia','nora','dev','translator','netpeak','pavlo']
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        miss = set(); errs = []
        for vw in [1360, 390]:
            pg = await b.new_page(viewport={'width': vw, 'height': 900})
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('http://localhost:8765/zz_i18n.html?lang=en'); await pg.wait_for_timeout(2500)
            async def go(h, wait=500):
                await pg.evaluate(f"location.hash='{h}'"); await pg.wait_for_timeout(wait)
            for h in ['ov', 'me', 'week', 'year', 'load', 'launches', 'streams', 'budget', 'rules', 'open', 'hol'] + ['me-' + s for s in SLUGS]:
                await go(h)
            await go('launches')
            n = await pg.locator('#main .lc').count()
            for i in range(n):
                await pg.locator('#main .lc').nth(i).click(); await pg.wait_for_timeout(120)
            await go('streams')
            if await pg.locator('#sx').count(): await pg.click('#sx'); await pg.wait_for_timeout(800)
            await go('rules')
            await pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)"); await pg.wait_for_timeout(300)
            await go('budget')
            await pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)"); await pg.wait_for_timeout(300)
            await go('ov')
            await pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)"); await pg.wait_for_timeout(300)
            # every week of the year in the week view, plus a few task popups
            nw = await pg.evaluate('__H.NW')
            await go('week')
            for w in range(nw):
                await pg.evaluate(f'__H.state.w={w};__H.render()'); await pg.wait_for_timeout(60)
                if w % 6 == 0:
                    ids = await pg.evaluate("[...document.querySelectorAll('[data-tp]')].slice(0,3).map(e=>e.dataset.tp)")
                    for tid in ids:
                        await pg.evaluate(f"__H.openTP({json.dumps(tid)})"); await pg.wait_for_timeout(150)
                        await pg.evaluate("document.querySelectorAll('#tp details').forEach(d=>d.open=true)"); await pg.wait_for_timeout(80)
                        await pg.keyboard.press('Escape')
            await pg.evaluate("__H.openAdd('Настя')"); await pg.wait_for_timeout(300); await pg.keyboard.press('Escape')
            for q in ['Medicom', 'бриф', 'zzzz']:
                await pg.fill('#fq', q); await pg.wait_for_timeout(500)
            await pg.fill('#fq', '')
            for sel, val in [('#fp', 'Нора'), ('#fs', 'pr'), ('#fp', ''), ('#fs', '')]:
                await pg.select_option(sel, val); await pg.wait_for_timeout(200)
            await pg.check('#fw'); await pg.wait_for_timeout(200); await pg.uncheck('#fw')
            m = await pg.evaluate('[...I18N.miss]')
            miss |= set(m)
            await pg.close()
        await b.close()
    json.dump(sorted(miss), open('/tmp/i18n_missing.json', 'w'), ensure_ascii=False, indent=0)
    print('missing', len(miss), 'errors', errs[:5])
asyncio.run(main())
os.remove(os.path.join(ROOT, 'zz_i18n.html'))
