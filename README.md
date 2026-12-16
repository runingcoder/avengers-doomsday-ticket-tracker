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

All you need is **Telegram** and **Python 3** (it works on any computer).

1. In Telegram, search for **@BotFather**, send `/newbot`, and pick a name. It gives you a **token**.
2. Download this repo and connect your bot:
   ```bash
   git clone https://github.com/runingcoder/avengers-doomsday-ticket-tracker.git
   cd avengers-doomsday-ticket-tracker
   python3 qfx_watch.py setup
   ```
3. Paste the token when it asks, then open your new bot in Telegram and press **START**.
   It then asks for your **favourite QFX** (e.g. `2` for Civil Mall), and you get a "connected" message.
4. Make it check every 5 minutes with one command from [Run it every 5 minutes](#run-it-every-5-minutes) below.

> **Using an AI coding agent** (Claude Code, Cursor, etc.)? Just ask it to read this README and
> set it up for you. You'll still need to create the bot and paste the token yourself.

## How it works

- Reads the same JSON that qfxcinemas.com uses for its **Now Showing** and **Coming Soon** lists.
- A movie counts as "booking open" when it shows up in Now Showing with show dates
  (or its show count goes above zero in Coming Soon).
- Alerts go to **Telegram** through your own bot.
- It repeats every 5 minutes until you acknowledge. After that it only pings again if booking
  opens at a cinema you haven't acknowledged yet.
- If QFX can't be reached for 30 minutes, you get one warning so it can't fail silently.
- It uses only the Python standard library, so there's nothing to `pip install`.

## Requirements

- Python 3.8+ (on Windows, the command may be `python` or `py` instead of `python3`)
- A Telegram account
- A computer that's on. It only checks while the computer is awake.

## Run it every 5 minutes

Run this from inside the repo folder, after `setup` has connected your bot. Tip: clone the repo
into your home folder rather than Desktop or Documents, which some systems block scheduled jobs from reading.

**macOS / Linux** (cron)

```bash
(crontab -l 2>/dev/null; echo "*/5 * * * * python3 $PWD/qfx_watch.py >> $HOME/.qfx-watch/watch.log 2>&1") | crontab -
```

**Windows** (Task Scheduler, in Command Prompt)

```bat
schtasks /Create /SC MINUTE /MO 5 /TN "QFX Doomsday Watch" /TR "pythonw \"%CD%\qfx_watch.py\""
```

`pythonw` runs it without popping up a window every 5 minutes.

**Test it** (any system)

```bash
python3 qfx_watch.py test     # sends a test alert to Telegram
python3 qfx_watch.py status   # what QFX shows right now
```

Your bot token and settings are saved in a `.qfx-watch` folder in your home directory, never
in this repo.

## Commands

| Command | What it does |
|---|---|
| `qfx_watch.py` | One check (this is what runs every 5 minutes) |
| `qfx_watch.py setup` | Connect or reconnect your Telegram bot |
| `qfx_watch.py status` | Show whether booking is open and where |
| `qfx_watch.py test` | Send a test Telegram alert |
| `qfx_watch.py ack` | Acknowledge from the terminal (same as tapping "Got it") |
| `qfx_watch.py reset` | Forget acknowledgements and start reminding again |
| `qfx_watch.py cinema <ID> [--only]` | Choose your favourite cinema (see below) |

To acknowledge, tap **✅ Got it** on the alert, or reply `ok` to the bot. Acknowledgement takes effect at the next check (within 5 minutes).

## Choosing your cinema

`setup` asks for your favourite QFX, but you can change it any time:

```bash
python3 qfx_watch.py cinema 2           # Civil Mall gets the 🚨 alert; other cinemas still ping you
python3 qfx_watch.py cinema 2 --only    # ONLY Civil Mall; ignore every other cinema
python3 qfx_watch.py cinema 2 5         # more than one favourite (Civil Mall + Bhatbhateni Bhaktapur)
python3 qfx_watch.py cinema             # list all cinema IDs
```

With no favourite set, you're alerted for every QFX the same way.

## Watching a different movie

Edit `~/.qfx-watch/config.json` and add `title_match`, a case-insensitive part of the movie title:

```json
{ "movie_id": "0", "title_match": "jumanji" }
```

Setting `movie_id` to `"0"` turns off the built-in Doomsday ID so only the title is matched.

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

- The log is `~/.qfx-watch/watch.log` (macOS / Linux).
- **macOS / Linux:** stop it with `crontab -e` and delete the `qfx_watch.py` line.
- **Windows:** stop it with `schtasks /Delete /TN "QFX Doomsday Watch" /F`.
- To remove everything, also delete the `.qfx-watch` folder in your home directory.

## Notes

- **It only runs while your computer is awake.** Nothing happens while the lid is closed.
- **Be gentle with QFX.** This reads QFX's website API, which isn't officially documented. Please
  don't check more often than every few minutes.
- **Keep your bot token private.** It lives only in `~/.qfx-watch/config.json` and is never part
  of this repo.
- Not affiliated with QFX Cinemas. If they change their website, this may break until it's updated.

## License

MIT
