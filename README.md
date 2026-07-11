# 🤖 Telegram AI Bot

A production-ready AI Telegram assistant powered by **Groq**, built with **Python** and
**python-telegram-bot**. It behaves like ChatGPT inside Telegram — answering questions,
writing code, summarizing text, translating languages, solving math, and remembering
conversation context per user.

---

## ✨ Features

- 💬 Natural AI chat replies via the Groq API
- 🧠 Per-user conversation memory (context-aware follow-ups)
- 🗄️ SQLite database for users, chat history, and token usage
- ⌨️ Typing indicator while the AI is "thinking"
- 📝 Markdown-formatted responses (code blocks, bold, etc.)
- 🛡️ Rate limiting to prevent abuse
- 📊 Token usage tracking per user and bot-wide
- 👮 Admin-only commands and statistics
- 🔄 `/reset` to clear conversation memory (with confirmation)
- 🔁 Automatic retry / reconnect on transient AI provider failures
- 🪵 Structured logging (startup, errors, new users, commands, AI requests/responses)
- 🔐 Secrets isolated in environment variables, never hard-coded
- 🧩 Modular, typed, PEP 8-compliant codebase

---

## 📁 Project Structure

```
telegram-ai-bot/
├── bot.py              # Entry point — builds the app and starts polling
├── config.py            # Loads and validates environment configuration
├── ai.py                 # Groq API client (requests, retries, token usage)
├── handlers.py           # Command / message / callback handlers
├── database.py           # SQLite schema and data access functions
├── utils.py              # Logging, rate limiting, admin checks, helpers
├── keyboards.py          # Inline keyboard layouts
├── requirements.txt      # Python dependencies
├── .env.example          # Template for required environment variables
├── .gitignore
├── README.md
└── logs/                 # Runtime log files (bot.log)
```

---

## 🚀 Installation (Local)

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/telegram-ai-bot.git
cd telegram-ai-bot
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate      # On Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and fill in your values (see table below).

### 5. Run the bot

```bash
python bot.py
```

---

## 🔑 Environment Variables

| Variable                  | Required | Description                                              |
|----------------------------|----------|-----------------------------------------------------------|
| `BOT_TOKEN`                 | ✅       | Telegram bot token from [@BotFather](https://t.me/BotFather) |
| `GROQ_API_KEY`               | ✅       | API key from [console.groq.com](https://console.groq.com/keys) |
| `GROQ_MODEL`                 | ❌       | Groq model name (default: `llama-3.3-70b-versatile`)    |
| `AI_TEMPERATURE`             | ❌       | Sampling temperature (default: `0.7`)                     |
| `AI_MAX_TOKENS`              | ❌       | Max tokens per AI response (default: `1024`)             |
| `AI_TIMEOUT_SECONDS`         | ❌       | HTTP timeout for AI requests (default: `30`)               |
| `AI_MAX_RETRIES`             | ❌       | Retry attempts on failure (default: `3`)                  |
| `MAX_HISTORY_MESSAGES`      | ❌       | Message pairs kept as memory per user (default: `10`)    |
| `ADMIN_IDS`                  | ❌       | Comma-separated Telegram user IDs with admin access       |
| `DB_PATH`                    | ❌       | SQLite file path (default: `bot_database.db`)             |
| `RATE_LIMIT_MESSAGES`       | ❌       | Max messages per window (default: `10`)                   |
| `RATE_LIMIT_WINDOW_SECONDS` | ❌       | Rate limit window in seconds (default: `60`)               |
| `LOG_DIR`                    | ❌       | Log directory (default: `logs`)                             |
| `LOG_LEVEL`                  | ❌       | Logging level (default: `INFO`)                             |

---

## 💬 Commands

| Command       | Description                                  |
|---------------|-----------------------------------------------|
| `/start`      | Welcome message and main menu                 |
| `/help`       | List available commands                       |
| `/about`      | About this bot                                 |
| `/reset`      | Clear your conversation memory (confirmation) |
| `/stats`      | View your personal usage stats                |
| `/adminstats` | Bot-wide statistics (admin only)               |

Any plain text message is sent directly to the AI and answered in context.

---

## ☁️ Deployment

### Deploy to GitHub

```bash
git init
git add .
git commit -m "Initial commit: production-ready Telegram AI bot"
git branch -M main
git remote add origin https://github.com/<your-username>/telegram-ai-bot.git
git push -u origin main
```

> ⚠️ `.env` is excluded via `.gitignore` — never commit real API keys.

### Deploy to Render

1. Push this repository to GitHub (see above).
2. On [Render](https://render.com), click **New → Background Worker** (recommended for
   long-polling bots) or **New → Web Service** if you prefer.
3. Connect your GitHub repository.
4. Configure the service:
   - **Environment**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python bot.py`
5. Add environment variables under **Environment → Environment Variables**:
   - `BOT_TOKEN`
   - `GROQ_API_KEY`
   - Any optional variables from the table above
6. Deploy. Render will build and start the bot automatically; check the **Logs** tab to
   confirm `Bot is up and polling for updates.` appears.

> 💡 SQLite persists to local disk. On Render's free tier, disks are ephemeral across
> deploys — for permanent history storage, attach a Render Disk or migrate to a managed
> database (e.g. PostgreSQL) for high-traffic deployments.

---

## 🖼️ Screenshots

_Add screenshots of the bot in action here, e.g.:_

```
docs/screenshot-start.png
docs/screenshot-chat.png
docs/screenshot-stats.png
```

---

## 🧱 Tech Stack

- **Language**: Python 3.12+
- **Bot Framework**: python-telegram-bot
- **AI Provider**: Groq API
- **Database**: SQLite
- **HTTP Client**: httpx
- **Deployment**: Render + GitHub

---

## 📄 License

This project is released under the [MIT License](https://opensource.org/licenses/MIT).
Feel free to use, modify, and distribute it for personal or commercial projects.
