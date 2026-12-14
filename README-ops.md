# Recipe book Mini App, operations

Telegram Mini App (Hebrew, RTL) for @Foodeyalbot. Static site served from GitHub Pages. Since Dec 14, 2026 it is invite-only and **each invited user sees only their own recipes**.

- Checkout: /workspace/recipe-book (repo: https://github.com/pizzageneral37-afk/recipe-book)
- Live: https://pizzageneral37-afk.github.io/recipe-book/
- Source data: /workspace/recipes/<slug>/ (recipe.md, cover.jpg, optional meta.json, video.info.json). Videos are never pushed.

## Users and ownership (contract with the bot routine)

Local files, **never committed** (listed in .gitignore; publish.sh also aborts if one is staged):

- /workspace/recipe-book/allowed_users.txt: invited Telegram usernames, one per line, without "@", case-insensitive. Currently: danivatz, bhillb. To invite someone, append their username and run publish.sh (this creates their empty book).
- /workspace/recipe-book/users.json: {"username_lowercase": telegram_user_id}. The routine fills it on first contact. May be missing.
- /workspace/recipe-book/allowed_chats.txt: legacy allow-list, if the routine still uses it.

Per recipe, /workspace/recipes/<slug>/meta.json:
- "owner_username": owner's Telegram username (lowercase, no "@").
- "owner_id": owner's numeric Telegram user id (optional if unknown).
- A recipe with neither field belongs to danivatz (Boss). /workspace/recipes/rose-ptitim-risotto has "owner_username": "danivatz".

## Published layout (public repo)

- data/<sha256 hex of "foodeyal:" + user_id>.json: the user's book, written when the id is known (from meta owner_id, or looked up in users.json by owner_username).
- data/<sha256 hex of "foodeyal:u:" + username_lowercase>.json: the same book keyed by username, written whenever the username is known. Fallback for when the id isn't known yet, or for a client that only has the username.
- Each file: {"count": N, "recipes": [...]}, same recipe fields as before, newest first. owner_id / owner_username are stripped from the published records.
- Every username in allowed_users.txt gets a (possibly empty) username file.
- There is no global recipes.json any more (removed and gitignored).
- covers/<slug>.webp: shared cover images (slug names, guessable; acceptable).
- Current files: 7d60b1a1…edc7.json = foodeyal:u:danivatz (risotto), c5609b12…bf7f.json = foodeyal:u:bhillb (empty). Id-keyed files appear once users.json has the ids.

App (app.js): reads Telegram.WebApp.initDataUnsafe.user; if there is no user (opened outside Telegram) it shows "כדי לראות את ספר המתכונים, פתח אותו מתוך הבוט @Foodeyalbot…". Otherwise it computes the hashes with SubtleCrypto, tries the id file first, then the username file (404 = try next / empty). Empty book: "עדיין אין מתכונים, שלח לבוט לינק לסרטון". Design, search, category chips and detail view are unchanged; index.html loads styles/app with ?v=5.

Security note: this is obscurity, not real security. The site is public and static, so anyone who knows or guesses a user id or username can compute the hash and fetch that file, and covers are shared. Fine for a private recipe book; don't store anything sensitive.

## Publish a new recipe

1. Put the recipe in /workspace/recipes/<slug>/ with recipe.md (sections "## מצרכים", "## אופן ההכנה", "## טיפים", optional "## הערות"; header bullets "**זמן:**", "**מנות:**", "**מקור:** <creator>, ... <url>") and cover.jpg.
2. meta.json: set "owner_username" (and "owner_id" if known). Optional overrides: {"category": "...", "tags": [...], "time": "20 דקות", "servings": "4", "source_url": "...", "creator": "...", "added_at": "YYYY-MM-DD"}
3. Run: bash /workspace/recipe-book/publish.sh

The script rebuilds data/*.json and covers/<slug>.webp (800px wide, cropped to 4:5 at most), removes stale data files, commits and pushes only if something changed, and exits 0. Pages updates in 1–3 minutes. The app fetches with no cache, so new recipes show the next time the app opens. Re-run publish.sh after users.json gains a new id, so that user's id-keyed file is written.

Without a category in meta.json, one is guessed from the title and description: ארוחות עיקריות, פסטה ופתיתים, מאפים, קינוחים, סלטים, מרקים, ארוחת בוקר.

## Preview and screenshots

    python3 -m http.server 18765 --bind 127.0.0.1 --directory /workspace/recipe-book &
    python3 tools/shot_users.py http://127.0.0.1:18765/ /workspace/recipe-book-shots   # mocks Telegram users danivatz / bhillb / outside
    python3 tools/shot.py http://127.0.0.1:18765/ /workspace/recipe-book-shots light    # old script: no Telegram user, now shows the "open from the bot" note

## Bot setup (done once)

Menu button "📖 המתכונים שלי" opens the Pages URL (setChatMenuButton, default for all chats), commands /start and /recipes, Hebrew description and short description. The token lives in env TELEGRAM_RECIPE_BOT_TOKEN and must never be written to this repo. This app never calls setWebhook or getUpdates.

## Grocery list for the nanny (grocery.txt contract)

Every recipe gets /workspace/recipes/<slug>/grocery.txt: ONE plain-text block (no markdown, pastes cleanly into WhatsApp/Viber), simple English for a Filipino nanny shopping in Metro Manila, under about 3500 chars. Format:

- Header: "GROCERY LIST - <English dish name> (<short description>)", "Servings: about N (...)", then one line "Store tips: SM Supermarket, Puregold, Robinsons. S&R for imported items."
- Sections in this order, only those needed, upper-case heading then "- " items: PRODUCE, MEAT & FISH, DAIRY & EGGS, DRY GOODS & PANTRY, SAUCES & CONDIMENTS, OTHERS, CHECK AT HOME (buy only if missing: salt, water, oil, pepper...).
- Each item: name plus Tagalog or local name where it helps (bawang = garlic, sibuyas = onion, kamatis = tomato, kamote = sweet potato), an exact amount in pack sizes PH stores sell ("1 pack 500g", "1 small bottle 250ml", "3 pcs"), scaled to the recipe, and a brand or store only for common items (SM Supermarket, Puregold, Robinsons, S&R). Name where imported or hard items are sold (S&R, Rustan's, Landmark, Healthy Options) and give a PH substitute for anything not sold here (ptitim becomes pearl couscous or orzo/risoni such as Barilla or San Remo; silan becomes date syrup at S&R, or honey).
- Peso prices only when taken from a real fetched source. Currently none are included.
- No emoji in the file (the app and the bot add the cart emoji).

The routine writes grocery.txt right after recipe.md for every new recipe, runs publish.sh, then sends the message with the bot.

build.py puts the text into each published record as "grocery" (null when the file is missing; the app then hides the button).

### In the app
Recipe detail view: button "Grocery list for nanny" opens a bottom sheet (English, LTR) with the text and a big Copy button (navigator.clipboard, falls back to a hidden textarea + execCommand, works in Telegram's webview) and a "Copied" toast. Deep link: ?r=<slug> on the app URL opens that recipe (e.g. https://pizzageneral37-afk.github.io/recipe-book/?r=rose-ptitim-risotto). A query parameter is used because Telegram rewrites the URL hash. index.html cache-busts styles/app with ?v=N: bump N whenever app.js or styles.css change (now 6).

### In the bot
    bash /workspace/recipe-book/tools/send_grocery.sh <chat_id> <slug>

Sends one message to the chat: heading "Grocery list for nanny (tap to copy)" plus the list inside a <pre> block (HTML parse mode, tapping the block copies it in Telegram), with an inline web_app button under it that opens the recipe in the Mini App. Uses env TELEGRAM_RECIPE_BOT_TOKEN and never prints it. Telegram's copy_text button is limited to 256 chars, so it is not used. Exit 0 = sent. Note web_app buttons only work in private chats.
Send it to the recipe's owner only (for Boss: chat 322931056). It is not sent automatically by build.py or publish.sh.

Test: python3 tools/shot_grocery.py <base-url> <out.png> [slug] (mock user danivatz, opens the recipe, opens the sheet, taps Copy, screenshots).

