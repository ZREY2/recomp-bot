# 💪 Recomp Coach

**An AI nutrition and workout logger that lives in Telegram.** Snap a photo of your meal and it
estimates calories and protein; log gym sessions in a table inside the chat; get progress charts on demand.
Built for my own body-recomposition goal (build muscle, lose fat) and running 24/7 on a free cloud VM.

<p align="center">
  <img src="docs/workout-table.png" width="300" alt="Workout table inside Telegram">
  &nbsp;&nbsp;
  <img src="docs/report.png" width="300" alt="Progress report">
</p>

## Features

- **📸 Photo → calories.** Send a food photo (with an optional caption like "ate half"). A vision model
  estimates kcal and protein, logs the meal, and replies with what's left for the day. Every log has an ↩️ Undo button.
- **💬 Natural-language logging.** "weight 59.4 waist 77.5", "yesterday dinner: duck + rice",
  "that rice was 2 cups not 1" — the model calls typed tools (`log_meal`, `edit_meal`, `set_day_stats`, …)
  to read and write the log.
- **🏋️ Workout table (Telegram Mini App).** `/workout` opens a form inside Telegram with last session's
  weights pre-filled, kg/lb switch, skip, add sets or new exercises. Saving shows ⬆️ / ➖ / ⬇️ per exercise
  against last time (estimated 1-rep max, so extra reps count as progress).
- **📊 `/report` dashboard.** One phone-friendly image: 14-day calories and protein vs target, weight and
  waist trend, and strength trends for key lifts.
- **🧠 Swappable AI.** Gemini (free tier) by default, Claude as a one-setting alternative. Retries with
  backoff and falls back to a lighter model when the API is overloaded.
- **🔔 Habits.** A 21:30 reminder if fewer than two meals are logged, `/missing` for gaps, `/week` for an AI weekly review.
- **🔒 Single-user and private.** The bot only answers its owner's Telegram ID; data stays in a local SQLite file.

## How it works

```
Telegram ──► bot.py ──► typed format? ──► workout.py (parsed locally, no AI)
   ▲            │
   │            └──────► coach.py ──► Gemini / Claude (tool calling loop)
   │                                       │
   │                                       ▼
   └────── reply / chart ◄── report.py ◄── db.py (SQLite: days, meals, workouts, settings)

webapp/index.html (GitHub Pages) ──► Telegram Mini App ──► sendData ──► bot.py
```

- The AI never writes to the database directly: it calls functions (tools) that the bot executes and
  validates, then sees the results (e.g. the day's new totals) before replying.
- Structured workout input is parsed without the AI, so it's instant, free and works during API outages.
- The Mini App is a static page; the bot packs the last numbers into its URL and the page sends results
  back through Telegram, so the page holds no keys or data.

## Tech stack

Python 3.10+ · python-telegram-bot (async, job queue) · Google Gen AI SDK (Gemini) / Anthropic SDK (Claude) ·
SQLite · Matplotlib · Telegram Mini Apps (HTML/JS) · Google Cloud Compute Engine (e2-micro) + systemd

## Commands

| Command | What it does |
|---|---|
| *(photo or text)* | Log food, body stats or a workout in plain language |
| `/workout` | Pick a session → fill in the table (or type one line per exercise) |
| `/exercises`, `/addex`, `/removeex` | View and edit the exercise list for each session |
| `/today` | Today's meals and what's left |
| `/report` | Progress dashboard image |
| `/week` | AI weekly review |
| `/missing` | Days with missing logs |
| `/undo`, `/export` | Remove the last meal · download a JSON backup |

## Setup

1. **Telegram bot:** message [@BotFather](https://t.me/BotFather) → `/newbot` → copy the token.
2. **AI key:** free Gemini key at [aistudio.google.com](https://aistudio.google.com) → *Get API key*
   (or a Claude key from console.anthropic.com with `AI_PROVIDER=claude`).
3. **Install:**
   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate     Mac/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```
4. **Configure:** copy `.env.example` → `.env` and fill in the keys; copy `profile.example.txt` →
   `profile.txt` and describe yourself (height, goals, usual meals).
5. **Run:** `python bot.py`, send `/start` — it replies with your user ID. Put it in `.env` as
   `ALLOWED_USER_ID` and restart. Now only you can use the bot.

### Workout table (optional)
Host `webapp/index.html` on GitHub Pages (public repo → *Settings → Pages → Deploy from branch*), then set
`WEBAPP_URL=https://<you>.github.io/<repo>/` in `.env`. Without it, `/workout` uses the text format:
one line per exercise, e.g. `44x10,9,8`, `100lbx8`, `-` to skip.

### Deploy 24/7 (free Google Cloud VM)
Create an **e2-micro** VM in `us-west1`, `us-central1` or `us-east1` with a **Standard persistent disk**
(Debian 12). Upload the project (including `.env` and `profile.txt`), then:
```bash
cd ~/recomp-bot && bash deploy/setup.sh      # venv, packages, swap, systemd service
journalctl -u recomp-bot -f                  # live logs
sudo systemctl restart recomp-bot            # after updating files
```

## Configuration (`.env`)

| Variable | Default | |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | — | from BotFather |
| `ALLOWED_USER_ID` | — | your Telegram user ID |
| `AI_PROVIDER` | `gemini` | or `claude` |
| `GEMINI_API_KEY` / `ANTHROPIC_API_KEY` | — | for the chosen provider |
| `GEMINI_MODEL`, `GEMINI_FALLBACKS` | `gemini-flash-latest`, lite models | tried in order when busy |
| `KCAL_TARGET`, `PROTEIN_TARGET` | `1900`, `120` | daily targets |
| `REMINDER_TIME`, `TZ_NAME` | `21:30`, `Asia/Hong_Kong` | evening log check |
| `WEBAPP_URL` | empty | workout table address |

## Project structure

```
bot.py            Telegram commands, messages, Mini App data, reminders
coach.py          coaching prompt, tool definitions, Gemini & Claude tool-calling loops
workout.py        sessions, set parser, progress comparison, Mini App links
report.py         /report dashboard (Matplotlib)
db.py             SQLite storage
config.py         settings from .env and profile.txt
webapp/           workout table (Telegram Mini App)
deploy/setup.sh   one-command server install (systemd)
```

## Privacy notes

`.env` (keys), `profile.txt` (personal details) and `*.db` / `seed.json` (food and workout logs) are
git-ignored. On Gemini's free tier, Google may use prompts and photos to improve its products.
