import sys, urllib.request, json
from playwright.sync_api import sync_playwright
base = sys.argv[1]; out = sys.argv[2]
UA = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36"
def proxy(route):
    u = route.request.url
    if u.startswith("http://127.0.0.1"): return route.continue_()
    try:
        req = urllib.request.Request(u, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=15) as r:
            route.fulfill(status=r.status, body=r.read(), headers={"content-type": r.headers.get("content-type","application/octet-stream"), "access-control-allow-origin": "*"})
    except Exception:
        route.abort()
cases = [
  ("danivatz", {"id": None, "username": "danivatz"}, True),
  ("bhillb", {"id": None, "username": "bhillb"}, True),
  ("Bhillb-caps", {"id": None, "username": "Bhillb"}, True),
  ("outside", None, False),
]
results = {}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    for name, user, intg in cases:
        ctx = b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, user_agent=UA)
        ctx.route("**/*", proxy)
        if intg:
            u = {k:v for k,v in user.items() if v is not None}
            ctx.add_init_script("window.__mockUser=%s;" % json.dumps(u))
            def tgmock(route, request=None, uu=u):
                body = ("window.Telegram={WebApp:{platform:'android',initData:'mock',version:'7.0',"
                        "initDataUnsafe:{user:%s},ready:function(){},expand:function(){},"
                        "setHeaderColor:function(){},setBackgroundColor:function(){},"
                        "BackButton:{onClick:function(){},show:function(){},hide:function(){}},"
                        "HapticFeedback:{impactOccurred:function(){},selectionChanged:function(){},notificationOccurred:function(){}}}};") % json.dumps(u)
                route.fulfill(status=200, body=body, headers={"content-type":"application/javascript", "access-control-allow-origin":"*"})
            ctx.route("**/telegram-web-app.js*", tgmock)
        reqs = []
        pg = ctx.new_page()
        pg.on("request", lambda r: reqs.append(r.url.split("?")[0].split("/recipe-book/")[-1]) if ("data/" in r.url or "recipes.json" in r.url) else None)
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(base, wait_until="networkidle"); pg.wait_for_timeout(1000)
        info = pg.evaluate("({count: document.querySelector('#count-line').textContent, empty: document.querySelector('#empty').hidden ? null : document.querySelector('#empty').textContent, cards: [...document.querySelectorAll('.card h2')].map(e=>e.textContent), toolsHidden: document.querySelector('.tools').hidden, tg: window.Telegram && Telegram.WebApp && {platform: Telegram.WebApp.platform, user: Telegram.WebApp.initDataUnsafe && Telegram.WebApp.initDataUnsafe.user}})")
        pg.screenshot(path=f"{out}/user-{name}-list.png")
        if info["cards"]:
            pg.click(".card"); pg.wait_for_timeout(900)
            info["detail_title"] = pg.evaluate("document.querySelector('#detail-view h1') && document.querySelector('#detail-view h1').textContent")
            pg.screenshot(path=f"{out}/user-{name}-detail.png")
        info["data_requests"] = reqs; info["errors"] = errs
        results[name] = info
        ctx.close()
    b.close()
print(json.dumps(results, ensure_ascii=False, indent=1))
