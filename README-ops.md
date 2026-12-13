# Recipe book Mini App, operations

Telegram Mini App (Hebrew, RTL) for @Foodeyalbot. Static site served from GitHub Pages.

- Checkout: /workspace/recipe-book (repo: https://github.com/pizzageneral37-afk/recipe-book)
- Live: https://pizzageneral37-afk.github.io/recipe-book/
- Source data: /workspace/recipes/<slug>/ (recipe.md, cover.jpg, optional meta.json). Videos are never pushed.

## Publish a new recipe

1. Put the recipe in /workspace/recipes/<slug>/ with recipe.md (sections "## מצרכים", "## אופן ההכנה", "## טיפים", optional "## הערות"; header bullets "**זמן:**", "**מנות:**", "**מקור:** <creator>, ... <url>") and cover.jpg.
2. Optional meta.json overrides any field: {"category": "...", "tags": [...], "time": "20 דקות", "servings": "4", "source_url": "...", "creator": "...", "added_at": "YYYY-MM-DD"}
3. Run: bash /workspace/recipe-book/publish.sh

The script rebuilds recipes.json and covers/<slug>.webp (800px wide, cropped to 4:5 at most), commits and pushes only if something changed, and exits 0. Pages updates in about a minute. The app fetches recipes.json with no cache, so new recipes show the next time the app opens.

Without a category in meta.json, one is guessed from the title and description: ארוחות עיקריות, פסטה ופתיתים, מאפים, קינוחים, סלטים, מרקים, ארוחת בוקר.

## Preview and screenshots

    python3 -m http.server 18765 --bind 127.0.0.1 --directory /workspace/recipe-book &
    python3 tools/shot.py http://127.0.0.1:18765/ /workspace/recipe-book-shots light   # or dark

## Bot setup (done once)

Menu button "📖 המתכונים שלי" opens the Pages URL (setChatMenuButton, default for all chats), commands /start and /recipes, Hebrew description and short description. The token lives in env TELEGRAM_RECIPE_BOT_TOKEN and must never be written to this repo. This app never calls setWebhook or getUpdates.
