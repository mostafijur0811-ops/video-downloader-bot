# ALL1 Video Downloader Bot

A production-ready Telegram bot that downloads videos directly inside
Telegram from **YouTube**, **TikTok**, and **Facebook**, powered entirely by
free, open-source tools (`yt-dlp`, `python-telegram-bot`, SQLite).

---

## ✨ Features

- 📺 YouTube, 🎵 TikTok, 📘 Facebook downloads via `yt-dlp`
- Quality selection before download
- Async download queue — multiple users can download at once, nothing blocks
- SQLite database, auto-created and auto-populated with defaults on first run
- Full **User System**: registration, activity tracking, per-user stats
- **Ban System** with configurable ban message and reason
- **Force-Join** gate (require users to join channels before using the bot)
- **Cooldown / anti-spam** system (admin-configurable)
- **Admin Panel** (in-chat, inline-keyboard driven):
  - Live statistics (users, downloads, errors, per-platform breakdown)
  - Broadcast messages to every registered user
  - Enable/disable each platform independently
  - Manage admins (add/remove)
  - Edit welcome message, contact info, donation info, cooldown time
  - Manage force-join channels
- Automatic temp-file cleanup after every upload + periodic orphan sweep
- Centralized logging (console + rotating file logs, errors logged separately)
- Clean, modular architecture — safe to extend with new platforms later

---

## 📁 Project Structure

```
all1_video_downloader_bot/
├── main.py                      # Application entrypoint
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── config/
│   ├── settings.py              # Permanent (.env-based) configuration
│   └── constants.py             # Static constants, callback data, defaults
├── database/
│   └── db_manager.py            # All SQLite schema + query helpers
├── utils/
│   ├── logger.py                # Centralized logging setup
│   ├── validators.py            # URL / input validation
│   ├── helpers.py                # Misc reusable helpers
│   ├── file_utils.py            # Filename/size helpers
│   └── time_utils.py            # Time formatting helpers
├── services/
│   ├── download_service.py      # yt-dlp engine wrapper
│   ├── queue_service.py         # Concurrent download queue (semaphore)
│   ├── platform_service.py      # Platform enable/disable logic
│   ├── cooldown_service.py      # Per-user cooldown tracking
│   ├── force_join_service.py    # Channel membership verification
│   └── cleanup_service.py       # Temp file cleanup
├── keyboards/
│   ├── user_keyboards.py        # Main menu, cancel, force-join, quality...
│   └── admin_keyboards.py       # Admin panel keyboards
├── handlers/
│   ├── start_handler.py         # /start command
│   ├── admin_handler.py         # /admin command + full admin panel logic
│   ├── callback_handler.py      # Inline button routing
│   ├── message_handler.py       # Text / unsupported content routing
│   ├── download_flow.py         # Download → upload → cleanup orchestration
│   ├── common.py                # Shared rendering helpers (ban/force-join/menu)
│   └── error_handler.py         # Global exception handler
├── workers/
│   └── cleanup_worker.py        # Periodic background temp-file sweep
├── downloads/                   # Runtime (auto-created)
├── temp/                        # Runtime (auto-created)
└── logs/                        # Runtime (auto-created)
```

---

## 🚀 Setup

### 1. Requirements

- Python 3.11+
- `ffmpeg` installed and available on your system `PATH` (required by yt-dlp
  to merge separate video/audio streams into a single MP4). Install it via
  your OS package manager, e.g.:
  - Ubuntu/Debian: `sudo apt install ffmpeg`
  - macOS (Homebrew): `brew install ffmpeg`
  - Windows: download from https://ffmpeg.org and add it to PATH
  - Termux: `pkg install ffmpeg`

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure

```bash
cp .env.example .env
```

Edit `.env` and set at minimum:

```
BOT_TOKEN=123456:ABC-your-real-token-from-BotFather
DEFAULT_ADMIN_ID=your_numeric_telegram_user_id
```

Get a bot token from [@BotFather](https://t.me/BotFather) on Telegram, and
your numeric user ID from [@userinfobot](https://t.me/userinfobot).

### 4. Run

```bash
python main.py
```

On first run the bot will automatically:
- Create the `database/`, `downloads/`, `temp/`, and `logs/` folders
- Create the SQLite database and every required table
- Insert default settings (welcome message, contact info, cooldown, etc.)
- Register `DEFAULT_ADMIN_ID` as the first admin

No manual SQL setup is ever required.

---

## 👮 Admin Usage

Send `/admin` to the bot (only works for registered admins) to open the
in-chat Admin Panel, from which you can manage everything without touching
the source code or database directly.

---

## 🔒 Force Join Setup

1. Add your bot as an **administrator** in the channel(s) you want to require.
2. In the Admin Panel → **Force Join** → **Add Channel**, send the channel as
   `@channelusername` (public channels) or its `-100xxxxxxxxxx` chat ID
   (private channels).
3. Toggle Force Join **Enabled**.

---

## ⚠️ Notes & Limits

- Telegram's Bot API limits file uploads to **50MB** for bots that are not
  connected to a self-hosted local Bot API server. `MAX_UPLOAD_SIZE_MB` in
  `.env` enforces this; videos exceeding it are rejected with a clear message
  instead of failing silently. If you run your own local Bot API server you
  can raise this limit up to 2000MB.
- Only use this bot to download content you have the rights to download.
  Respect each platform's Terms of Service and applicable copyright law.

---

## 🖥 Deployment

This project runs unmodified on:
- Linux / VPS
- Windows
- macOS
- Docker (build an image with `python:3.11-slim` + `ffmpeg` installed, then
  `pip install -r requirements.txt` and `CMD ["python", "main.py"]`)
- Android (Termux)

No source code changes are required between environments — everything
environment-specific is driven by `.env`.

---

## 🧩 Extending With New Platforms

`yt-dlp` supports far more sites than YouTube/TikTok/Facebook out of the box.
To add a new platform:

1. Add its key/domains to `config/constants.py`
   (`SUPPORTED_PLATFORMS`, `PLATFORM_LABELS`, `PLATFORM_ICONS`, `PLATFORM_DOMAINS`).
2. The database, keyboards, download engine, and admin panel all read from
   these shared constants automatically — no other code changes needed.
