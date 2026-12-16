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
4. Start it with one command from [Start it](#start-it) below.
5. In Telegram, send your bot **/cinema** to pick or change your favourite QFX any time.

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

## Start it

Run this from inside the repo folder, after `setup` has connected your bot. It keeps running, replies
to your Telegram commands instantly, and checks QFX every 5 minutes.

**macOS / Linux**

```bash
nohup python3 qfx_watch.py loop >> ~/.qfx-watch/watch.log 2>&1 &
```

**Windows** (Command Prompt)

```bat
start "" pythonw qfx_watch.py loop
```

That's enough for a release that's a few days away. It stops if you restart the computer, so just
run it again after a reboot.

**Want it to survive reboots?** Schedule a run every minute instead. The bot then takes up to a
minute to reply, but you never have to restart it:

```bash
# macOS / Linux (cron)
(crontab -l 2>/dev/null; echo "* * * * * python3 $PWD/qfx_watch.py >> $HOME/.qfx-watch/watch.log 2>&1") | crontab -
```

```bat
:: Windows (Task Scheduler)
schtasks /Create /SC MINUTE /MO 1 /TN "QFX Doomsday Watch" /TR "pythonw \"%CD%\qfx_watch.py\""
```

Tip: clone the repo into your home folder rather than Desktop or Documents, which some systems block
scheduled jobs from reading.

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
| `qfx_watch.py loop` | Keep running: instant Telegram replies, QFX checked every 5 minutes |
| `qfx_watch.py` | One run: answers Telegram, checks QFX if 5 minutes have passed (for cron) |
| `qfx_watch.py setup` | Connect or reconnect your Telegram bot |
| `qfx_watch.py status` | Show whether booking is open and where |
| `qfx_watch.py test` | Send a test Telegram alert |
| `qfx_watch.py ack` | Acknowledge from the terminal (same as tapping "Got it") |
| `qfx_watch.py reset` | Forget acknowledgements and start reminding again |
| `qfx_watch.py cinema <ID> [--only]` | Choose your favourite cinema (see below) |

To acknowledge, tap **✅ Got it** on the alert, or reply `ok` to the bot. Acknowledgement takes effect at the next check (within 5 minutes).

## Choosing your cinema

The easiest way is to send your bot **/cinema** in Telegram. You get a button for every QFX: tap to
add or remove a favourite (⭐), and use the bottom button to switch between alerts from
**all cinemas** and **favourites only**. Send **/status** to see if booking is open right now.

Or from the terminal:

```bash
python3 qfx_watch.py cinema 2           # Civil Mall gets the 🚨 alert; other cinemas still ping you
python3 qfx_watch.py cinema 2 --only    # ONLY Civil Mall; ignore every other cinema
python3 qfx_watch.py cinema 2 5         # more than one favourite (Civil Mall + Bhatbhateni Bhaktapur)
python3 qfx_watch.py cinema             # list all cinema IDs
```

With no favourite set, you're alerted for every QFX the same way.

## Alerts in a Telegram group

Want the whole squad to get the ping?

1. Add your bot to the group.
2. As the person who ran `setup`, send **/watchhere** in the group. Alerts now go there.
3. Anyone in the group can use **/cinema**, **/status** and the **✅ Got it** button. The first
   person to tap "Got it" stops the reminders for everyone.

Send **/watchhere** in your private chat with the bot to move alerts back. Only the person who set
up the bot can move alerts, so group members can't redirect them.

> In groups, Telegram only shows the bot commands and button taps, not normal messages. So use the
> **Got it** button there rather than replying "ok".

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

## Logs and stopping

- The log is `~/.qfx-watch/watch.log` (macOS / Linux).
- **Stop `loop`:** macOS / Linux `pkill -f "qfx_watch.py loop"`. On Windows, end the `pythonw.exe` task in Task Manager.
- **Stop the scheduled version:** macOS / Linux `crontab -e` and delete the `qfx_watch.py` line.
  Windows `schtasks /Delete /TN "QFX Doomsday Watch" /F`.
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
