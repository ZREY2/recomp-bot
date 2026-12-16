# Recomp Coach — Telegram bot

Send food photos, workouts and body stats to your own Telegram bot. The AI (Gemini on the
free tier by default, or Claude) estimates calories and protein, logs everything, and replies
with what's left for the day. `/report` sends a chart dashboard.
Your history from the old tracker (Oct 19 – Dec 13) is in `seed.json` and is imported
automatically on first run.

## What you can send

| Send | What happens |
|---|---|
| 📸 Food photo (caption optional: "lunch, ate half", "2 cups rice") | Estimates kcal and protein, logs it, shows today's totals and an ↩️ Undo button |
| `chicken box + 1 cup rice` | Logs from text |
| `Pull: pull-up 6.8x9,8,7 / row 39x9,8,9 / pulldown 28x9,9` | Logs the workout and compares it with last time |
| `weight 59.4 waist 77.5 steps 11000 creatine` | Logs body stats |
| `that rice was 2 cups not 1` / `remove the bananas` | Fixes the log |
| `yesterday dinner: duck + rice` | Logs to yesterday |
| Any question ("is tuna ok daily?") | Answers like a coach |

Commands (type `/` in the chat to see the menu):
- `/workout` — tap Push / Pull / Legs, see your last numbers, then type one line per exercise
  in order (`44x10,9,8`, `100lbx8` for lb, `-` to skip). Logged instantly without the AI, with
  ⬆️ / ➖ / ⬇️ versus last time and an Undo button. "Other / cardio" takes free text.
- **Workout table (optional):** if `WEBAPP_URL` is set, `/workout` shows Push / Pull / Legs buttons
  that open a table inside Telegram — kg and reps boxes per set, last weights pre-filled, Skip,
  + Add set, kg/lb switch — and a Save button. See "Workout table setup" below.
- `/today` — today's meals and what's left
- `/report` — dashboard image: 14-day calories and protein vs target, weight and waist trend,
  and strength trends (chest press, row, shoulder press as estimated 1-rep max; pull-up assistance)
- `/week` — AI weekly review
- `/missing` — days in the last week with missing logs
- `/undo` — remove the last logged meal
- `/export` — JSON backup of everything

At 21:30 it pings you if fewer than 2 meals are logged that day.

## Setup (about 15 minutes)

**1. Create the bot.** In Telegram, open **@BotFather** → `/newbot` → pick a name and a
username ending in `bot`. Copy the **token**.

**2. Get a free Gemini API key.** Go to **aistudio.google.com** → sign in with Google →
**Get API key** → **Create API key**. No credit card is needed for the free tier.
Note: on the free tier Google may use your prompts and photos to improve its products.

**3. Install.** You need Python 3.10+.
```bash
cd recomp-bot
python -m venv .venv
# Windows:  .venv\Scripts\activate      Mac/Linux:  source .venv/bin/activate
pip install -r requirements.txt
```

**4. Configure.** Copy `.env.example` to `.env` and paste in your bot token and Gemini key.

**5. Lock it to you.** Run `python bot.py`, open your bot in Telegram and send `/start`.
It replies with your user id. Put it in `.env` as `ALLOWED_USER_ID=...`, stop the bot (Ctrl+C) and
run it again. From now on the bot ignores everyone else.

**6. Use it.** Send `/start` again, then a food photo, then try `/report`.

## Workout table setup (Telegram Mini App, free)

Telegram needs the table page (`webapp/index.html`) at a public https address. GitHub Pages is free:
1. Sign in at **github.com** → **New repository** → name it `recomp-workout` → **Public** → Create.
2. **Add file → Upload files** → drag in `webapp/index.html` → **Commit changes**.
3. **Settings → Pages** → Source: **Deploy from a branch** → Branch: **main** / **(root)** → Save.
4. After a minute, the page is at `https://YOUR-USERNAME.github.io/recomp-workout/`.
5. In `.env` set `WEBAPP_URL=https://YOUR-USERNAME.github.io/recomp-workout/` and restart the bot.

The page holds no keys or data of its own: the bot packs your last numbers into the link each time
you send `/workout`, and the table sends the result straight back to your bot. Leave `WEBAPP_URL`
empty to use the type-one-line-per-exercise version instead.

## Switching AI

- **Gemini (default, free):** `AI_PROVIDER=gemini`. `GEMINI_MODEL=gemini-flash-latest` always points to
  Google's newest Flash model. If you get "model not found" or quota (429) errors, open AI Studio,
  check which Flash models your free tier includes, and put that exact name in `GEMINI_MODEL`.
  Free-tier limits are per minute and per day; a few dozen messages a day is fine.
- **Claude (paid, often more careful estimates):** set `AI_PROVIDER=claude` and `ANTHROPIC_API_KEY`
  (console.anthropic.com → add credit → API keys; separate from a Claude Pro plan).
  `CLAUDE_MODEL=claude-haiku-5-5` is the cheaper option.

Restart the bot after changing `.env`. Your log stays the same whichever AI you use.

## Running it 24/7

The bot only works while `python bot.py` is running.
- **Your laptop:** fine to try it out, but it stops when the laptop sleeps.
- **A small cloud server** (e.g. Railway, Render, a cheap VPS): upload this folder, set the variables
  from `.env` in the host's settings, start command `python bot.py`. It uses polling, so no web
  address is needed. Use a host with a **persistent disk** and set `DB_PATH` to a file on it,
  otherwise your log resets when the server restarts.
- Use `/export` now and then to keep a backup.

## Files

- `bot.py` — Telegram commands and message handling
- `coach.py` — coaching rules (`STATIC_PROMPT`), logging tools, Gemini and Claude tool loops
- `report.py` — the `/report` dashboard image
- `workout.py` — the `/workout` menu, set parser and progress comparison
- `webapp/index.html` — the workout table (Telegram Mini App), hosted on GitHub Pages
- `db.py` — SQLite storage (`recomp.db`): days, meals, workouts
- `config.py` — settings from `.env`
- `seed.json` — your history from the old tracker
