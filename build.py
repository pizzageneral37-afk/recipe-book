#!/usr/bin/env python3
"""Build recipes.json + compressed covers from /workspace/recipes/*/ (recipe.md, cover.jpg, meta.json, video.info.json)."""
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
    }
    for k, v in meta.items():
        rec[k] = v
    if meta.get("time"): rec["time"] = short_time(meta["time"]) 
    if not rec["category"]:
        rec["category"] = guess_cat(rec["title"] + " " + rec["description"])
    out.append(rec)

out.sort(key=lambda r: r["added_at"], reverse=True)
# drop covers of recipes that no longer exist
keep = {os.path.basename(r["cover"]) for r in out if r["cover"]}
for f in os.listdir(COV):
    if f not in keep: os.remove(os.path.join(COV, f))
data = {"count": len(out), "recipes": out}
new = json.dumps(data, ensure_ascii=False, indent=1) + "\n"
path = os.path.join(OUT, "recipes.json")
old = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
if new != old:
    open(path, "w", encoding="utf-8").write(new)
print(f"built {len(out)} recipe(s)")
