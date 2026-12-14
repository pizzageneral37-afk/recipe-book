import sys, json, urllib.request
from playwright.sync_api import sync_playwright
base = sys.argv[1]; out = sys.argv[2]; slug = sys.argv[3] if len(sys.argv) > 3 else "rose-ptitim-risotto"
UA = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36"
def proxy(route):
    u = route.request.url
    if u.startswith("http://127.0.0.1") or "github.io" in u: return route.continue_()
    try:
        req = urllib.request.Request(u, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=15) as r:
            route.fulfill(status=r.status, body=r.read(), headers={"content-type": r.headers.get("content-type","application/octet-stream"), "access-control-allow-origin": "*"})
    except Exception:
        route.abort()
u = {"id": 322931056, "username": "danivatz"}
tgjs = ("window.Telegram={WebApp:{platform:'android',initData:'mock',version:'7.0',initDataUnsafe:{user:%s},ready:function(){},expand:function(){},"
        "setHeaderColor:function(){},setBackgroundColor:function(){},BackButton:{onClick:function(){},show:function(){},hide:function(){}},"
        "HapticFeedback:{impactOccurred:function(){},selectionChanged:function(){},notificationOccurred:function(){}}}};") % json.dumps(u)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, user_agent=UA, permissions=["clipboard-read","clipboard-write"])
    ctx.route("**/*", proxy)
    ctx.route("**/telegram-web-app.js*", lambda r: r.fulfill(status=200, body=tgjs, headers={"content-type":"application/javascript","access-control-allow-origin":"*"}))
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    sep = "&" if "?" in base else "?"
    pg.goto(base + sep + "r=" + slug, wait_until="networkidle"); pg.wait_for_timeout(1000)
    res = {"deep_link_title": pg.evaluate("document.querySelector('#detail-view h1') && document.querySelector('#detail-view h1').textContent"), "url_hash": pg.evaluate("location.hash")}
    res["button"] = pg.evaluate("document.querySelector('#grocery') && document.querySelector('#grocery').textContent")
    pg.click("#grocery", timeout=5000); pg.wait_for_timeout(600)
    res["sheet_text_head"] = pg.evaluate("document.querySelector('#gs-text').textContent.split('\\n')[0]")
    pg.click("#gs-copy"); pg.wait_for_timeout(500)
    res["toast"] = pg.evaluate("document.querySelector('#toast').textContent")
    res["clipboard_matches"] = pg.evaluate("navigator.clipboard.readText()") == pg.evaluate("document.querySelector('#gs-text').textContent")
    pg.screenshot(path=out)
    res["errors"] = errs
    print(json.dumps(res, ensure_ascii=False, indent=1))
    b.close()
