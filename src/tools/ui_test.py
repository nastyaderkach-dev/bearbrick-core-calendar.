import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for vw in [1360,700,390]:
            pg=await b.new_page(viewport={'width':vw,'height':900})
            errs=[]; pg.on('pageerror',lambda e: errs.append(str(e))); pg.on('console',lambda m: errs.append(m.text) if m.type=='error' else None)
            await pg.goto('http://localhost:8765/index.html'); await pg.wait_for_timeout(1500)
            out=[]
            for hs in ['me','me-james','me-smm','week','year','load','launches','streams','budget','rules']:
                await pg.evaluate(f"location.hash='{hs}'"); await pg.wait_for_timeout(400)
                txt=await pg.evaluate("document.querySelector('#main').innerText.slice(0,80).replace(/\\s+/g,' ')")
                sw=await pg.evaluate('document.documentElement.scrollWidth')
                out.append(f'{hs}: sw={sw} | {txt}')
            # interactions
            await pg.evaluate("location.hash='week'"); await pg.wait_for_timeout(300)
            await pg.click('#nw'); await pg.click('#nw'); await pg.click('#pw')
            await pg.evaluate("location.hash='ov'"); await pg.wait_for_timeout(500); await pg.click('#rgrid .wk >> nth=20'); await pg.wait_for_timeout(300)
            for sel,val in [('#fp','Джеймс'),('#fs','pr'),('#fp',''),('#fs','')]:
                await pg.select_option(sel,val); await pg.wait_for_timeout(200)
            await pg.check('#fw'); await pg.uncheck('#fw')
            await pg.fill('#fq','Medicom'); await pg.wait_for_timeout(400); await pg.fill('#fq','')
            await pg.evaluate("location.hash='launches'"); await pg.wait_for_timeout(300)
            n=await pg.locator('#main .lc').count()
            for i in range(n):
                await pg.locator('#main .lc').nth(i).click(); await pg.wait_for_timeout(100)
            await pg.evaluate("location.hash='streams'"); await pg.wait_for_timeout(300)
            await pg.click('#sx'); await pg.wait_for_timeout(500); await pg.click('#sc')
            await pg.evaluate("location.hash='rules'"); await pg.wait_for_timeout(300)
            await pg.evaluate("document.querySelector('#cfgd').open=true"); await pg.select_option('#sm-mode','month'); await pg.wait_for_timeout(300)
            await pg.fill('#cy-brief','40'); await pg.press('#cy-brief','Tab'); await pg.wait_for_timeout(300)
            await pg.click('#cr'); await pg.evaluate("document.querySelector('#cfgd').open=true"); await pg.select_option('#sm-mode','week')
            await pg.evaluate("location.hash='load'"); await pg.wait_for_timeout(300)
            await pg.click('.heat td[data-w] >> nth=5'); await pg.wait_for_timeout(300)
            await pg.evaluate("location.hash='year'"); await pg.wait_for_timeout(300)
            await pg.click('.yr td[data-w] >> nth=3'); await pg.wait_for_timeout(300)
            await pg.evaluate("location.hash='me-james'"); await pg.wait_for_timeout(300)
            await pg.click('#main .rs [data-w] >> nth=10'); await pg.wait_for_timeout(300)
            print(vw, '\n  '+'\n  '.join(out)); print('  ERR',errs)
            await pg.close()
        await b.close()
asyncio.run(main())
