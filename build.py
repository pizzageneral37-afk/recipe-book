#!/usr/bin/env python3
"""Build per-user data/<hash>.json files + compressed covers from /workspace/recipes/*/ (recipe.md, cover.jpg, meta.json, video.info.json)."""
import json, os, re, sys, datetime
from PIL import Image

SRC = os.environ.get("RECIPES_DIR", "/workspace/recipes")
OUT = os.path.dirname(os.path.abspath(__file__))
COV = os.path.join(OUT, "covers")
os.makedirs(COV, exist_ok=True)

CATS = [
    ("פסטה ופתיתים", ["פסטה", "פתיתים", "ספגטי", "ניוקי", "לזניה", "אטריות", "ריזוטו", "פנה"]),
    ("קינוחים", ["עוגה", "עוגת", "עוגיות", "שוקולד", "קינוח", "גלידה", "מוס", "טארט", "בראוניז", "קרם"]),
    ("מאפים", ["בצק", "מאפה", "לחם", "פיתה", "בורקס", "פוקאצ׳ה", "פוקצ'ה", "חלה", "פיצה", "קיש", "לחמניות"]),
    ("סלטים", ["סלט"]),
    ("מרקים", ["מרק"]),
    ("ארוחת בוקר", ["שקשוקה", "חביתה", "פנקייק", "בוקר", "גרנולה"]),
    ("ארוחות עיקריות", ["עוף", "בשר", "דג", "סלמון", "קציצות", "שניצל", "סטייק", "אורז", "תבשיל"]),
]

def slug_items(text):
    return [re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", l).strip() for l in text.splitlines() if re.match(r"^\s*(?:[-*•]|\d+[.)])\s+", l)]

def strip_md(s):
    return re.sub(r"\*\*(.+?)\*\*", r"\1", s).strip()

def parse_md(md):
    r = {}
    lines = md.splitlines()
    m = next((l for l in lines if l.startswith("# ")), "")
    t = m[2:].strip()
    mm = re.match(r"^(.*?)\s*\(([^)]*)\)\s*$", t)
    r["title"], r["title_en"] = (mm.group(1).strip(), mm.group(2).strip()) if mm else (t, "")
    sections, cur = {"_head": []}, "_head"
    for l in lines:
        if l.startswith("## "):
            cur = l[3:].strip(); sections[cur] = []
        elif not l.startswith("# "):
            sections[cur].append(l)
    head = "\n".join(sections["_head"])
    paras = [p.strip() for p in head.split("\n\n") if p.strip() and not p.strip().startswith("-")]
    r["description"] = strip_md(paras[0]) if paras else ""
    for item in slug_items(head):
        item = strip_md(item)
        k, _, v = item.partition(":")
        k, v = k.strip(), v.strip()
        if k == "זמן": r["time"] = v
        elif k == "מנות": r["servings"] = None if "לא צוין" in v else v
        elif k == "מקור":
            u = re.search(r"https?://\S+", v)
            if u: r["source_url"] = u.group(0).rstrip(").,")
            r["creator"] = v.split(",")[0].strip()
    def sec(*names):
        for n in names:
            for k in sections:
                if k.startswith(n): return [strip_md(x) for x in slug_items("\n".join(sections[k]))]
        return []
    r["ingredients"] = sec("מצרכים", "מרכיבים")
    r["steps"] = sec("אופן ההכנה", "הוראות", "הכנה")
    r["tips"] = sec("טיפים")
    r["notes"] = sec("הערות")
    return r

def guess_cat(text):
    for c, kws in CATS:
        if any(k in text for k in kws): return c
    return "ארוחות עיקריות"

def short_time(t):
    if not t: return None
    m = re.search(r"(\d+)\s*(?:–|-)?\s*(\d+)?\s*(דק|שע)", t)
    if not m: return t
    n = m.group(1) + ("–" + m.group(2) if m.group(2) else "")
    return n + (" דק׳" if m.group(3) == "דק" else " שע׳")

def cover(slug, folder):
    src = os.path.join(folder, "cover.jpg")
    if not os.path.exists(src): return None
    dst = os.path.join(COV, slug + ".webp")
    if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
        return "covers/" + slug + ".webp"
    im = Image.open(src).convert("RGB")
    w, h = im.size
    tw = min(800, w)
    th = round(h * tw / w)
    # cap very tall (9:16) frames to 4:5 centered crop so the file stays small
    maxh = round(tw * 1.25)
    im = im.resize((tw, th), Image.LANCZOS)
    if th > maxh:
        top = (th - maxh) // 2
        im = im.crop((0, top, tw, top + maxh))
    im.save(dst, "WEBP", quality=78, method=6)
    return "covers/" + slug + ".webp"

out = []
for slug in sorted(os.listdir(SRC)):
    folder = os.path.join(SRC, slug)
    md_path = os.path.join(folder, "recipe.md")
    if not os.path.isdir(folder) or not os.path.exists(md_path): continue
    p = parse_md(open(md_path, encoding="utf-8").read())
    info = {}
    ip = os.path.join(folder, "video.info.json")
    if os.path.exists(ip):
        try: info = json.load(open(ip, encoding="utf-8"))
        except Exception: info = {}
    meta = {}
    mp = os.path.join(folder, "meta.json")
    if os.path.exists(mp): meta = json.load(open(mp, encoding="utf-8"))
    added = meta.get("added_at") or datetime.date.fromtimestamp(os.path.getmtime(md_path)).isoformat()
    title_orig = (info.get("title") or "")
    title_orig = re.sub(r"^[\d.,KkMm]+\s*views.*?\|\s*", "", title_orig).split("|")[0].strip()
    title_orig = re.split(r"(?<=[!?.])\s", title_orig)[0]
    if len(title_orig) > 120: title_orig = title_orig[:117].rsplit(" ", 1)[0] + "…"
    gp = os.path.join(folder, "grocery.txt")
    grocery = open(gp, encoding="utf-8").read().strip() if os.path.exists(gp) else None
    rec = {
        "slug": slug,
        "title": p["title"],
        "title_original": title_orig or p.get("title_en", ""),
        "title_en": p.get("title_en", ""),
        "description": p["description"],
        "category": None,
        "tags": [],
        "time": short_time(p.get("time")),
        "time_full": p.get("time"),
        "servings": p.get("servings"),
        "ingredients": p["ingredients"],
        "steps": p["steps"],
        "tips": p["tips"],
        "notes": p["notes"],
        "source_url": p.get("source_url") or info.get("webpage_url"),
        "creator": p.get("creator") or info.get("uploader") or info.get("channel"),
        "added_at": added,
        "cover": cover(slug, folder),
        "grocery": grocery,
    }
    for k, v in meta.items():
        rec[k] = v
    if meta.get("time"): rec["time"] = short_time(meta["time"]) 
    if not rec["category"]:
        rec["category"] = guess_cat(rec["title"] + " " + rec["description"])
    out.append(rec)

out.sort(key=lambda r: r["added_at"], reverse=True)

# ---- per-user data files -------------------------------------------------
# Each user gets data/<sha256("foodeyal:" + telegram_user_id)>.json and/or
# data/<sha256("foodeyal:u:" + lowercase_username)>.json (fallback when the id is unknown).
import hashlib, shutil
DEFAULT_OWNER = "danivatz"
HERE = OUT
DATA = os.path.join(OUT, "data")

def read_json(path, default):
    try:
        with open(path, encoding="utf-8") as f: return json.load(f)
    except Exception: return default

def norm_user(u):
    return str(u or "").strip().lstrip("@").lower()

def h_id(uid):
    return hashlib.sha256(("foodeyal:" + str(uid)).encode("utf-8")).hexdigest()

def h_name(name):
    return hashlib.sha256(("foodeyal:u:" + norm_user(name)).encode("utf-8")).hexdigest()

allowed = []
ap = os.path.join(HERE, "allowed_users.txt")
if os.path.exists(ap):
    for l in open(ap, encoding="utf-8"):
        u = norm_user(l)
        if u and not u.startswith("#") and u not in allowed: allowed.append(u)
users = {norm_user(k): str(v) for k, v in (read_json(os.path.join(HERE, "users.json"), {}) or {}).items() if v not in (None, "")}
id_to_name = {}
for k, v in users.items(): id_to_name.setdefault(v, k)

# owner per recipe -> (username or None, id or None)
groups = {}   # username -> list of recipes (recipes without a username are keyed by "id:<id>")
PRIVATE = ("owner_id", "owner_username")
for rec in out:
    oid = rec.get("owner_id")
    oid = str(oid) if oid not in (None, "") else None
    oname = norm_user(rec.get("owner_username")) or None
    if not oid and not oname:
        oname = DEFAULT_OWNER
    if not oname and oid: oname = id_to_name.get(oid)
    if not oid and oname: oid = users.get(oname)
    rec["_owner_id"], rec["_owner_name"] = oid, oname
    key = oname or ("id:" + oid)
    if allowed and oname and oname not in allowed:
        print(f"note: {rec['slug']} belongs to @{oname}, who is not in allowed_users.txt (still published to that user's own file)")
    groups.setdefault(key, []).append(rec)

# every allowed user gets a file, so invited users see a proper empty book before their first recipe
for u in allowed:
    groups.setdefault(u, [])

os.makedirs(DATA, exist_ok=True)
written = {}
for key, recs in groups.items():
    uname = None if key.startswith("id:") else key
    ids = {r["_owner_id"] for r in recs if r["_owner_id"]}
    if uname and users.get(uname): ids.add(users[uname])
    if not uname: ids.add(key[3:])
    pub = [{k: v for k, v in r.items() if k not in PRIVATE and not k.startswith("_")} for r in recs]
    body = json.dumps({"count": len(pub), "recipes": pub}, ensure_ascii=False, indent=1) + "\n"
    names = []
    if uname: names.append(h_name(uname))
    for i in sorted(ids): names.append(h_id(i))
    for n in names:
        if n in written and written[n] != key:
            print(f"warning: hash collision between {written[n]} and {key}", file=sys.stderr)
        written[n] = key
        p = os.path.join(DATA, n + ".json")
        old = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
        if old != body: open(p, "w", encoding="utf-8").write(body)
for f in os.listdir(DATA):
    if f.endswith(".json") and f[:-5] not in written: os.remove(os.path.join(DATA, f))
# no global list of all recipes in the public repo
gp = os.path.join(OUT, "recipes.json")
if os.path.exists(gp): os.remove(gp)
for r in out:
    r.pop("_owner_id", None); r.pop("_owner_name", None)
print(f"built {len(out)} recipe(s) into {len(written)} per-user file(s) for {len(groups)} user(s)")
for key in sorted(groups):
    print(f"  {key}: {len(groups[key])} recipe(s)")
