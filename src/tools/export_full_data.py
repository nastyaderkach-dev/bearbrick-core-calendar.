import json
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page()
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(2500)
    d=pg.evaluate('window.__D()'); json.dump(d,open('/tmp/full_data.json','w'),ensure_ascii=False)
    print(len(d['tasks']), list(d.keys()))
    b.close()
