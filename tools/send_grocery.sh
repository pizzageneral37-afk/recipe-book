#!/usr/bin/env bash
# Usage: send_grocery.sh <chat_id> <slug>
# Sends /workspace/recipes/<slug>/grocery.txt to the chat as a tap-to-copy <pre> block (HTML parse mode),
# with a heading line above it and an inline button "Grocery list for nanny" that opens that recipe in the Mini App.
# Needs env TELEGRAM_RECIPE_BOT_TOKEN (never printed). Exit 0 = sent, 1 = failed (reason on stderr).
set -euo pipefail
if [ "$#" -ne 2 ]; then echo "usage: send_grocery.sh <chat_id> <slug>" >&2; exit 2; fi
export CHAT="$1" SLUG="$2"
python3 - <<'PY'
import os, sys, json, html, urllib.request, urllib.error
chat, slug = os.environ["CHAT"], os.environ["SLUG"]
tok = os.environ.get("TELEGRAM_RECIPE_BOT_TOKEN")
if not tok: sys.exit("send_grocery: TELEGRAM_RECIPE_BOT_TOKEN is not set")
if "/" in slug or slug.startswith("."): sys.exit("send_grocery: bad slug")
path = os.path.join(os.environ.get("RECIPES_DIR", "/workspace/recipes"), slug, "grocery.txt")
if not os.path.exists(path): sys.exit("send_grocery: no grocery.txt for " + slug)
text = open(path, encoding="utf-8").read().strip()
if len(text) > 3800: sys.exit("send_grocery: grocery.txt too long (%d chars)" % len(text))
body = {
  "chat_id": int(chat) if chat.lstrip("-").isdigit() else chat,
  "parse_mode": "HTML",
  "disable_web_page_preview": True,
  "text": "\U0001F6D2 <b>Grocery list for nanny (tap to copy)</b>\n<pre>" + html.escape(text, quote=False) + "</pre>",
  "reply_markup": {"inline_keyboard": [[{"text": "\U0001F6D2 Grocery list for nanny",
      "web_app": {"url": "https://pizzageneral37-afk.github.io/recipe-book/?r=" + slug}}]]},
}
req = urllib.request.Request("https://api.telegram.org/bot" + tok + "/sendMessage",
      data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
except urllib.error.HTTPError as e:
    try: d = json.load(e)
    except Exception: d = {"ok": False, "description": "http %s" % e.code}
except Exception as e:
    d = {"ok": False, "description": type(e).__name__}
if d.get("ok"):
    print("sent message_id", d["result"]["message_id"], "to", chat, "for", slug)
else:
    sys.exit("send_grocery: failed: " + str(d.get("description")))
PY
