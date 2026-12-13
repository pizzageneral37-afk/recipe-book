
import sys, urllib.request
from playwright.sync_api import sync_playwright
base = sys.argv[1]; out = sys.argv[2]; scheme = sys.argv[3] if len(sys.argv) > 3 else "light"
sfx = "" if scheme == "light" else "-" + scheme
UA = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36"
def proxy(route):
    u = route.request.url
    if u.startswith("http://127.0.0.1"): return route.continue_()
    try:
        req = urllib.request.Request(u, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=15) as r:
            route.fulfill(status=r.status, body=r.read(), headers={"content-type": r.headers.get("content-type","application/octet-stream"), "access-control-allow-origin": "*"})
    except Exception as e:
        route.abort()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, color_scheme=scheme, user_agent=UA)
    ctx.route("**/*", proxy)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    if scheme == "dark":
        pg.add_init_script("""document.addEventListener('DOMContentLoaded',()=>{const s=document.documentElement.style;
        s.setProperty('--tg-theme-bg-color','#212121');s.setProperty('--tg-theme-secondary-bg-color','#0f0f0f');
        s.setProperty('--tg-theme-text-color','#ffffff');s.setProperty('--tg-theme-hint-color','#aaaaaa');s.setProperty('--tg-theme-section-bg-color','#1c1c1d');});""")
    pg.goto(base, wait_until="networkidle"); pg.wait_for_timeout(800)
    pg.screenshot(path=out + "/list" + sfx + ".png")
    pg.click(".card"); pg.wait_for_timeout(900)
    pg.screenshot(path=out + "/detail" + sfx + ".png")
    pg.click(".ing button >> nth=0"); pg.click(".ing button >> nth=2"); pg.click(".steps button >> nth=0")
    pg.evaluate("window.scrollTo(0, 620)"); pg.wait_for_timeout(500)
    pg.screenshot(path=out + "/detail-scrolled" + sfx + ".png")
    pg.evaluate("window.scrollTo(0, 1700)"); pg.wait_for_timeout(300)
    pg.screenshot(path=out + "/detail-bottom" + sfx + ".png")
    pg.evaluate("localStorage.clear()")
    print("page errors:", errs)
    b.close()
