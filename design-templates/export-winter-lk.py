from pathlib import Path
from playwright.sync_api import sync_playwright
import qrcode
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'exports'
OUT.mkdir(exist_ok=True)
qrcode.make('https://www.tennis.de/spielen/spielbetrieb/turniersuche.html#detail/870385').save(ROOT/'design-templates/winter-lk-qr.png')
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page(viewport={'width':1400,'height':2000},device_scale_factor=1)
    page.goto((ROOT/'design-templates/winter-lk-2026.html').as_uri())
    page.evaluate("Promise.all(Array.from(document.images, img => img.decode()))")
    for ident,size in [('feed',(1080,1350)),('story',(1080,1920)),('print',(1240,1754))]:
        locator=page.locator('#'+ident)
        box=locator.bounding_box()
        assert (round(box['width']),round(box['height'])) == size
        assert locator.evaluate("(e)=>e.scrollHeight<=e.clientHeight+1 && e.scrollWidth<=e.clientWidth+1"), ident+' overflows'
        locator.screenshot(path=str(OUT/f'winter-lk-cup-2026-{ident}.png'),animations='disabled')
    browser.close()
