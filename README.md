# Avengers: Doomsday Ticket Tracker 🎟️

**Be the first in Nepal to book Avengers: Doomsday.** This tracker pings you on Telegram the
moment ticket booking opens at **QFX Cinemas**, then nags you until you've actually booked.

Built for *Avengers: Doomsday* (Dec 18, 2026), but it works for any movie on QFX. It checks QFX every
5 minutes, flags your favourite cinema, and **keeps reminding you until you tap "Got it"**,
so you can't sleep through it.

```
🚨🚨 BHATBHATENI BHAKTAPUR OPEN: Avengers: Doomsday tickets!

⭐ Priority: Bhatbhateni Bhaktapur
Also open (16): Apex Mall, Bageshwori, CG Mall, Chhaya Center, Civil Mall, ...
Dates: 2026-12-18, 2026-12-19, 2026-12-20
Book: https://www.qfxcinemas.com/

[ ✅ Got it, stop reminding ]  [ 🎟️ Open QFX ]
```

## TL;DR

You need a Mac and Telegram.

1. In Telegram, search for **@BotFather**, send `/newbot`, and pick a name. It gives you a **token**.
2. In the Mac Terminal, run:
   ```bash
   git clone https://github.com/runingcoder/avengers-doomsday-ticket-tracker.git
   cd avengers-doomsday-ticket-tracker
   ./install.sh
   ```
3. Paste the token when it asks, then open your new bot in Telegram and press **START**.

That's it. You'll get a "connected" message, and it starts watching.

> **Using an AI coding agent** (Claude Code, Cursor, etc.)? Just ask it to read this README and
> set it up for you. You'll still need to create the bot and paste the token yourself.

## How it works

- Reads the same JSON that qfxcinemas.com uses for its **Now Showing** and **Coming Soon** lists.
- A movie counts as "booking open" when it shows up in Now Showing with show dates
  (or its show count goes above zero in Coming Soon).
- Alerts go to **Telegram** (through your own bot) and to a **macOS notification**.
- It repeats every 5 minutes until you acknowledge. After that it only pings again if booking
  opens at a cinema you haven't acknowledged yet.
- If QFX can't be reached for 30 minutes, you get one warning so it can't fail silently.
- It uses only the Python standard library, so there's nothing to `pip install`.

## Requirements

- macOS (it uses `launchd` for scheduling and `osascript` for notifications)
- Python 3.8+
- A Telegram account

## Setup

**1. Create a Telegram bot** (about 1 minute)

In Telegram, message [@BotFather](https://t.me/BotFather), send `/newbot`, pick a name, and copy
the **token** it gives you (looks like `123456789:AA...`).

**2. Install**

```bash
git clone https://github.com/runingcoder/avengers-doomsday-ticket-tracker.git
cd avengers-doomsday-ticket-tracker
./install.sh
```

The installer copies the script to `~/.qfx-watch/`, asks for your bot token, and waits while you
open your bot in Telegram and press **START**. You'll get a "connected" message, and the watcher
starts checking every 5 minutes.

> Why `~/.qfx-watch`? macOS often blocks background jobs from reading `~/Desktop` and `~/Documents`,
> so the scheduled job runs a copy from your home folder.

**3. Test it**

```bash
python3 ~/.qfx-watch/qfx_watch.py test     # sends a test alert
python3 ~/.qfx-watch/qfx_watch.py status   # what QFX shows right now
```

## Commands

| Command | What it does |
|---|---|
| `qfx_watch.py` | One check (this is what runs every 5 minutes) |
| `qfx_watch.py setup` | Connect or reconnect your Telegram bot |
| `qfx_watch.py status` | Show whether booking is open and where |
| `qfx_watch.py test` | Send a test Telegram + Mac notification |
| `qfx_watch.py ack` | Acknowledge from the terminal (same as tapping "Got it") |
| `qfx_watch.py reset` | Forget acknowledgements and start reminding again |

To acknowledge, tap **✅ Got it** on the alert, reply `ok` to the bot, or double-click
`ack.command`. Acknowledgement takes effect at the next check (within 5 minutes).

## Watching a different movie or cinema

Edit `~/.qfx-watch/config.json`. Any key here overrides the default:

```json
{
  "telegram_bot_token": "...",
  "telegram_chat_id": "...",
  "movie_id": "723",
  "title_match": "doomsday",
  "priority_cinemas": { "5": "Bhatbhateni Bhaktapur" }
}
```

- `title_match` is a case-insensitive part of the movie title. It's the easiest field to change.
  Use a `movie_id` that matches nothing (like `"0"`) if you only want to match by title.
- `priority_cinemas` are flagged with 🚨 in the alert. You'll still be alerted for every QFX cinema.

QFX cinema IDs:

| ID | Cinema | ID | Cinema |
|---|---|---|---|
| 1 | Labim Mall | 11 | Apex Mall |
| 2 | Civil Mall | 12 | Cineflix |
| 3 | Chhaya Center | 13 | Skyline Mall |
| 4 | Durbar Cinemax | 18 | Rising Mall |
| 5 | Bhatbhateni Bhaktapur | 19 | Trade Mall |
| 7 | Bhatbhateni Butwal | 20 | CG Mall |
| 8 | Bageshwori | 21 | City Square Mall |
| 9 | Jalma | 22 | Guna Cinema |
| 10 | One Stop Mall | | |

## Logs and uninstalling

- Log: `~/.qfx-watch/watch.log`
- Stop and remove the scheduled job: `./uninstall.sh` (this keeps `~/.qfx-watch`; delete that folder to remove everything)

## Notes

- **It only runs while your Mac is awake.** `launchd` runs a check right after the Mac wakes, but
  nothing happens while the lid is closed.
- **Be gentle with QFX.** This reads QFX's website API, which isn't officially documented. Please
  don't check more often than every few minutes.
- **Keep your bot token private.** It lives only in `~/.qfx-watch/config.json` and is never part
  of this repo.
- Not affiliated with QFX Cinemas. If they change their website, this may break until it's updated.

## License

MIT
