#!/usr/bin/env python3
"""Watch QFX Cinemas for Avengers: Doomsday ticket booking and nag until acknowledged.

Usage:
  qfx_watch.py            run once: answer Telegram, and check QFX if 5 min have passed
                          (schedule it every minute; QFX is still only checked every 5)
  qfx_watch.py loop       stay running and reply to Telegram instantly (recommended)
  qfx_watch.py setup      connect your Telegram bot (asks for the @BotFather token)
  qfx_watch.py ack        acknowledge the cinemas that are open right now
                          (or tap "Got it" / reply "ok" to the Telegram alert)
  qfx_watch.py status     show what QFX reports right now, without alerting
  qfx_watch.py test       send a test Telegram + Mac notification
  qfx_watch.py reset      forget acknowledgements (start nagging again)
  qfx_watch.py cinema 2   make cinema ID 2 (Civil Mall) your 🚨 priority
  qfx_watch.py cinema 2 --only   ...and ignore every other cinema
"""
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

HOME = os.environ.get("QFX_WATCH_HOME") or os.path.expanduser("~/.qfx-watch")
CONFIG_PATH = os.path.join(HOME, "config.json")
STATE_PATH = os.path.join(HOME, "state.json")

API = "https://website-api.qfxcinemas.com/api/v3/external"
BOOKING_URL = "https://www.qfxcinemas.com/"

DEFAULT_CONFIG = {
    "movie_id": "723",                    # Avengers: Doomsday on QFX
    "title_match": "doomsday",            # fallback match on title
    "priority_cinemas": {},               # set with `setup` or `cinema <ID>`; empty = no favourite
    "only_priority": False,               # True = ignore cinemas not in priority_cinemas
    "telegram_bot_token": "",             # from @BotFather
    "telegram_chat_id": "",               # filled in by `qfx_watch.py setup`
    "error_alert_after_failures": 6,      # 6 x 5 min = 30 min of API failures
    "check_every_seconds": 290,           # QFX check interval (~5 min)
}

CINEMAS = {
    "1": "Labim Mall", "2": "Civil Mall", "3": "Chhaya Center", "4": "Durbar Cinemax",
    "5": "Bhatbhateni Bhaktapur", "7": "Bhatbhateni Butwal", "8": "Bageshwori", "9": "Jalma",
    "10": "One Stop Mall", "11": "Apex Mall", "12": "Cineflix", "13": "Skyline Mall",
    "18": "Rising Mall", "19": "Trade Mall", "20": "CG Mall", "21": "City Square Mall",
    "22": "Guna Cinema",
}

ACK_WORDS = {"ok", "okay", "ack", "got it", "gotit", "stop", "done", "yes", "👍", "✅"}


def log(msg):
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}", flush=True)


def load_json(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


def env_config():
    """Settings from environment variables (for servers like Railway). config.json still wins,
    so changes made with /cinema or /watchhere stick while the process is up."""
    env, out = os.environ, {}
    for key, name in (("telegram_bot_token", "TELEGRAM_BOT_TOKEN"),
                      ("telegram_chat_id", "TELEGRAM_CHAT_ID"),
                      ("owner_id", "TELEGRAM_OWNER_ID"),
                      ("movie_id", "QFX_MOVIE_ID"),
                      ("title_match", "QFX_TITLE_MATCH")):
        if env.get(name):
            out[key] = env[name].strip()
    if env.get("QFX_CINEMAS"):                       # e.g. "5,2"
        ids = [i.strip() for i in env["QFX_CINEMAS"].split(",") if i.strip() in CINEMAS]
        out["priority_cinemas"] = {i: CINEMAS[i] for i in ids}
    if env.get("QFX_ONLY_FAVOURITES"):
        out["only_priority"] = env["QFX_ONLY_FAVOURITES"].strip().lower() in ("1", "true", "yes")
    return out


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    cfg.update(env_config())
    cfg.update(load_json(CONFIG_PATH, {}))
    return cfg


# ---------------------------------------------------------------- QFX

def get_json(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Macintosh) qfx-watch",
        "Accept": "application/json",
        "Origin": "https://www.qfxcinemas.com",
        "Referer": "https://www.qfxcinemas.com/",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def is_target(movie, cfg):
    return (str(movie.get("movie_id")) == cfg["movie_id"]
            or cfg["title_match"] in str(movie.get("movie_title", "")).lower())


def parse_cinemas(movie):
    """available_cinemas looks like 'Apex Mall|Apex Mall|11,Bageshwori|Bageshwori|8,...'"""
    out = {}
    for part in str(movie.get("available_cinemas") or "").split(","):
        bits = part.split("|")
        if len(bits) >= 3 and bits[-1].strip():
            out[bits[-1].strip()] = bits[0].strip()
    for cid in str(movie.get("cine_ids") or "").split(","):
        cid = cid.strip()
        if cid and cid not in out:
            out[cid] = f"Cinema #{cid}"
    return out


def check(cfg):
    """Return (open_cinemas {id: name}, dates [..], title) — empty dict if not bookable yet."""
    now = get_json(f"{API}/now-showing-movies")
    if not now.get("status"):
        raise RuntimeError(f"now-showing API returned status=false: {now.get('message')}")
    hit = next((m for m in now["Records"]["data"] if is_target(m, cfg)), None)
    if hit:
        dates = [d for d in str(hit.get("available_dates") or "").split(",") if d]
        return parse_cinemas(hit), dates, hit.get("movie_title", "Avengers: Doomsday")

    # Not in now-showing; check coming-soon's show counter as a second signal.
    soon = get_json(f"{API}/coming-soon-movies?limit=1000&currentPage=1&rtk=true")
    if not soon.get("status"):
        raise RuntimeError(f"coming-soon API returned status=false: {soon.get('message')}")
    for m in soon["Records"]["data"]:
        if is_target(m, cfg):
            try:
                count = int(m.get("now_showing_count") or 0)
            except ValueError:
                count = 0
            if count > 0:
                return {"?": "Unknown cinema (shows appeared)"}, [], m.get("movie_title")
            return {}, [], m.get("movie_title")
    log("Warning: movie not found in now-showing or coming-soon lists")
    return {}, [], "Avengers: Doomsday"


# ---------------------------------------------------------------- notifications

def mac_notify(title, body):
    """Desktop notification on macOS; silently skipped elsewhere (Telegram still sends)."""
    if sys.platform != "darwin":
        return

    def q(s):  # AppleScript string literal (no \u escapes, unlike json.dumps)
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    script = f'display notification {q(body)} with title {q(title)} sound name "Glass"'
    try:
        subprocess.run(["osascript", "-e", script], check=False, timeout=15)
    except (OSError, subprocess.SubprocessError) as e:
        log(f"Mac notification failed: {e}")


def tg(cfg, method, **params):
    token = cfg.get("telegram_bot_token")
    if not token:
        raise RuntimeError("telegram_bot_token not set")
    data = urllib.parse.urlencode(
        {k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in params.items()}
    ).encode()
    url = f"https://api.telegram.org/bot{token}/{method}"
    try:
        wait = int(params.get("timeout", 0) or 0) + 20   # long-poll needs a longer HTTP timeout
        with urllib.request.urlopen(url, data=data, timeout=wait) as r:
            res = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        res = json.loads(e.read().decode("utf-8", "replace") or "{}")
    if not res.get("ok"):
        raise RuntimeError(f"Telegram {method}: {res.get('description', res)}")
    return res["result"]


def telegram_ready(cfg):
    return bool(cfg.get("telegram_bot_token") and cfg.get("telegram_chat_id"))


def targets(cfg):
    """Where alerts go: the alert chat (e.g. a group) plus the owner's private chat."""
    out = [str(cfg["telegram_chat_id"])]
    owner = owner_id(cfg)
    if owner and owner not in out:
        out.append(owner)
    return out


def telegram(cfg, text, ack_button=False, markup=None, to=None):
    """Send to one chat (`to`), or to every alert target when `to` is None."""
    if not telegram_ready(cfg):
        log("Telegram not configured: run `python3 ~/.qfx-watch/qfx_watch.py setup`")
        return False
    if to is None:
        return all([telegram(cfg, text, ack_button, markup, to=t) for t in targets(cfg)])
    params = {"chat_id": to, "text": text,
              "disable_web_page_preview": "true"}
    if ack_button:
        params["reply_markup"] = {"inline_keyboard": [[
            {"text": "✅ Got it, stop reminding", "callback_data": "ack"},
            {"text": "🎟️ Open QFX", "url": BOOKING_URL},
        ]]}
    if markup:
        params["reply_markup"] = markup
    try:
        tg(cfg, "sendMessage", **params)
        log("Telegram sent")
        return True
    except Exception as e:  # noqa: BLE001
        log(f"Telegram failed: {e}")
        return False


BOT_COMMANDS = [
    {"command": "cinema", "description": "Choose your favourite QFX cinema"},
    {"command": "status", "description": "Is booking open right now?"},
    {"command": "watchhere", "description": "Send alerts to this chat (owner only)"},
    {"command": "help", "description": "What this bot does"},
]
HELP_TEXT = (
    "🎟️ I watch QFX and ping you the moment Avengers: Doomsday booking opens.\n\n"
    "/cinema - pick your favourite QFX (it gets the 🚨 alert)\n"
    "/status - is booking open right now?\n"
    "/watchhere - send alerts to this chat, e.g. a group (only the owner can do this)\n\n"
    "When an alert comes, tap \"Got it\" (or reply \"ok\") to stop the reminders."
)


def update_config(cfg, **changes):
    cfg_file = load_json(CONFIG_PATH, {})
    cfg_file.update(changes)
    save_json(CONFIG_PATH, cfg_file)
    cfg.update(changes)


def cinema_menu(cfg):
    prio, only = cfg["priority_cinemas"], cfg.get("only_priority")
    rows, row = [], []
    for cid, name in CINEMAS.items():
        row.append({"text": ("⭐ " if cid in prio else "") + name, "callback_data": f"cin:{cid}"})
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([
        {"text": "🔕 Only favourites" if only else "🔔 All cinemas", "callback_data": "only"},
        {"text": "✖ Clear favourites", "callback_data": "cin:none"},
    ])
    fav = ", ".join(prio.values()) or "none"
    alerts = "only your favourites" if only else "every QFX cinema"
    text = (f"⭐ Favourite: {fav}\n🔔 Alerts for: {alerts}\n\n"
            "Tap a cinema to add/remove it. The bottom-left button switches between "
            "all cinemas and favourites only.")
    return text, {"inline_keyboard": rows}


def status_text(cfg, state):
    fav = ", ".join(cfg["priority_cinemas"].values()) or "none"
    try:
        open_cinemas, dates, title = check(cfg)
    except Exception as e:  # noqa: BLE001
        return f"⚠️ Couldn't reach QFX right now: {e}"
    if not open_cinemas:
        head = f"⏳ {title}: not bookable yet."
    else:
        head = f"🎟️ {title} is OPEN at {len(open_cinemas)} cinema(s)."
        prio_open = [n for c, n in open_cinemas.items() if c in cfg["priority_cinemas"]]
        if prio_open:
            head += "\n⭐ Including " + ", ".join(prio_open) + "!"
        if dates:
            head += "\nDates: " + ", ".join(dates)
    return f"{head}\n\nFavourite: {fav}\nLast scheduled check: {state.get('last_check', 'never')}"


def handle_callback(cfg, cb):
    data, note = cb.get("data", ""), None
    if data == "ack":
        note = "Acknowledged ✅"
    elif data.startswith("cin:"):
        cid = data[4:]
        prio = dict(cfg["priority_cinemas"])
        if cid == "none":
            prio = {}
            note = "Favourites cleared"
        elif cid in prio:
            prio.pop(cid)
            note = f"Removed {CINEMAS.get(cid, cid)}"
        elif cid in CINEMAS:
            prio[cid] = CINEMAS[cid]
            note = f"⭐ {CINEMAS[cid]} added"
        changes = {"priority_cinemas": prio}
        if not prio:
            changes["only_priority"] = False
        update_config(cfg, **changes)
    elif data == "only":
        if not cfg["priority_cinemas"]:
            note = "Pick a favourite cinema first"
        else:
            update_config(cfg, only_priority=not cfg.get("only_priority"))
            note = ("Only your favourites will alert" if cfg["only_priority"]
                    else "Every QFX cinema will alert")
    if data != "ack" and note and "first" not in note:
        text, markup = cinema_menu(cfg)
        m = cb.get("message", {})
        try:
            tg(cfg, "editMessageText", chat_id=m["chat"]["id"], message_id=m["message_id"],
               text=text, reply_markup=markup)
        except Exception as e:  # noqa: BLE001
            log(f"Couldn't update cinema menu: {e}")
        log(f"Telegram: {note}")
    try:
        tg(cfg, "answerCallbackQuery", callback_query_id=cb["id"], text=note or "")
    except Exception:  # noqa: BLE001
        pass
    return data == "ack"


def owner_id(cfg):
    """The Telegram user who ran setup. Older configs: the private chat ID is the user ID."""
    oid = str(cfg.get("owner_id") or "")
    if not oid and not str(cfg.get("telegram_chat_id", "")).startswith("-"):
        oid = str(cfg.get("telegram_chat_id", ""))
    return oid


def process_telegram(cfg, state, wait=0):
    """Answer bot commands and buttons. Returns True if the user acknowledged an alert."""
    if not telegram_ready(cfg):
        return False
    if state.get("menu_version") != 2:
        try:
            tg(cfg, "setMyCommands", commands=BOT_COMMANDS)
            state["menu_version"] = 2
        except Exception as e:  # noqa: BLE001
            log(f"Couldn't set bot menu: {e}")
    try:
        updates = tg(cfg, "getUpdates", offset=state.get("tg_offset", 0), timeout=int(wait))
    except Exception as e:  # noqa: BLE001
        log(f"Telegram getUpdates failed: {e}")
        return False
    want = False
    owner = owner_id(cfg)
    for u in updates:
        state["tg_offset"] = u["update_id"] + 1
        me = str(cfg["telegram_chat_id"])
        cb = u.get("callback_query")
        allowed = targets(cfg)
        if cb and str(cb.get("message", {}).get("chat", {}).get("id")) in allowed:
            want = handle_callback(cfg, cb) or want
        msg = u.get("message") or {}
        chat_id = str(msg.get("chat", {}).get("id"))
        text = str(msg.get("text", "")).strip()
        cmd = text.split()[0].split("@")[0].lower() if text else ""

        if cmd == "/watchhere" and msg:
            if str(msg.get("from", {}).get("id")) == owner:
                update_config(cfg, telegram_chat_id=chat_id, owner_id=owner)
                where = msg["chat"].get("title") or "this chat"
                log(f"Alerts moved to {where} ({chat_id})")
                telegram(cfg, f"✅ Alerts for Avengers: Doomsday will now come to {where}.\n"
                              "Anyone here can use /cinema, /status and the \"Got it\" button.",
                         to=chat_id)
            else:
                try:
                    tg(cfg, "sendMessage", chat_id=chat_id,
                       text="Only the person who set up this bot can move alerts here.")
                except Exception:  # noqa: BLE001
                    pass
            continue
        if chat_id not in allowed:
            continue
        if chat_id == me and msg.get("migrate_to_chat_id"):           # group upgraded to supergroup: new ID
            update_config(cfg, telegram_chat_id=str(msg["migrate_to_chat_id"]))
            log(f"Group moved to new ID {msg['migrate_to_chat_id']}")
            continue
        if cmd == "/cinema":
            t, markup = cinema_menu(cfg)
            telegram(cfg, t, markup=markup, to=chat_id)
        elif cmd == "/status":
            telegram(cfg, status_text(cfg, state), to=chat_id)
        elif cmd in ("/help", "/start"):
            telegram(cfg, HELP_TEXT, to=chat_id)
        elif text.lower() in ACK_WORDS:
            want = True
    return want


def alert(cfg, title, body, ack_button=False):
    mac_notify(title, body)
    telegram(cfg, f"{title}\n\n{body}", ack_button=ack_button)


def build_message(cfg, open_cinemas, new_ids, dates, movie_title):
    prio = cfg["priority_cinemas"]
    prio_open = [open_cinemas[c] for c in open_cinemas if c in prio]
    new_prio = [open_cinemas[c] for c in new_ids if c in prio]
    if new_prio:
        title = f"🚨🚨 {' + '.join(new_prio).upper()} OPEN: {movie_title} tickets!"
    else:
        title = f"🎟️ {movie_title} booking is OPEN on QFX"
    lines = []
    if prio_open:
        lines.append("⭐ Priority: " + ", ".join(prio_open))
    elif prio:
        lines.append("⭐ " + ", ".join(prio.values()) + ": not open yet")
    others = [n for c, n in open_cinemas.items() if c not in prio]
    if others:
        label = "Also open" if prio else "Open at"
        lines.append(f"{label} ({len(others)}): " + ", ".join(others))
    if dates:
        lines.append("Dates: " + ", ".join(dates))
    lines.append(f"Book: {BOOKING_URL}")
    lines.append('Repeats every 5 min until you tap "Got it" (or reply "ok").')
    return title, "\n".join(lines)


def ack_cinemas(state, open_cinemas):
    state["acked"] = sorted(set(state.get("acked", [])) | set(open_cinemas))
    log("Acknowledged: " + ", ".join(open_cinemas.values()))


# ---------------------------------------------------------------- commands

def cmd_run(cfg, wait=0):
    state = load_json(STATE_PATH, {"acked": [], "failures": 0, "error_alerted": False})
    ack_wanted = process_telegram(cfg, state, wait)

    # Telegram is answered every run (every minute); QFX is only checked every ~5 minutes.
    if time.time() - state.get("last_qfx_ts", 0) < cfg["check_every_seconds"]:
        if ack_wanted:
            last = state.get("last_open") or {}
            if last:
                ack_cinemas(state, last)
                telegram(cfg, "✅ Acknowledged: " + ", ".join(last.values())
                         + "\nI'll only ping you again if a new cinema opens. Enjoy! 🍿")
            else:
                telegram(cfg, "Nothing is open yet, still watching. 👀")
        save_json(STATE_PATH, state)
        return
    state["last_qfx_ts"] = time.time()
    try:
        open_cinemas, dates, title = check(cfg)
    except Exception as e:  # noqa: BLE001
        state["failures"] = state.get("failures", 0) + 1
        log(f"Check failed ({state['failures']} in a row): {e}")
        if state["failures"] >= cfg["error_alert_after_failures"] and not state.get("error_alerted"):
            alert(cfg, "⚠️ QFX watcher can't reach QFX",
                  f"{state['failures']} checks failed in a row. Last error: {e}\n"
                  f"Check manually: {BOOKING_URL}")
            state["error_alerted"] = True
        save_json(STATE_PATH, state)
        return
    state["failures"], state["error_alerted"] = 0, False
    state["last_open"] = open_cinemas
    state["last_check"] = datetime.now().isoformat(timespec="seconds")

    if ack_wanted:
        if open_cinemas:
            ack_cinemas(state, open_cinemas)
            telegram(cfg, "✅ Acknowledged: " + ", ".join(open_cinemas.values())
                     + "\nI'll only ping you again if a new cinema opens. Enjoy! 🍿")
        else:
            telegram(cfg, "Nothing is open yet, still watching. 👀")

    if not open_cinemas:
        log(f"{title}: not bookable yet")
        save_json(STATE_PATH, state)
        return

    if cfg.get("only_priority"):
        open_cinemas = {c: n for c, n in open_cinemas.items() if c in cfg["priority_cinemas"]}
        if not open_cinemas:
            log("Open elsewhere, but not at your priority cinema yet")
            save_json(STATE_PATH, state)
            return

    acked = set(state.get("acked", []))
    new_ids = [c for c in open_cinemas if c not in acked]
    if not new_ids:
        log(f"Open at {len(open_cinemas)} cinemas, all acknowledged — staying quiet")
        save_json(STATE_PATH, state)
        return

    t, body = build_message(cfg, open_cinemas, new_ids, dates, title)
    log(f"ALERT: {t} | unacknowledged: {[open_cinemas[c] for c in new_ids]}")
    alert(cfg, t, body, ack_button=True)
    save_json(STATE_PATH, state)


def cmd_loop():
    """Stay running: answer Telegram instantly (long polling), check QFX every ~5 minutes."""
    log("Loop started: replying to Telegram instantly, checking QFX every ~5 minutes")
    while True:
        cfg = load_config()                      # pick up /cinema and `cinema` changes
        if not telegram_ready(cfg):
            cmd_run(cfg)
            time.sleep(cfg["check_every_seconds"])
            continue
        state = load_json(STATE_PATH, {})
        due_in = cfg["check_every_seconds"] - (time.time() - state.get("last_qfx_ts", 0))
        try:
            cmd_run(cfg, wait=max(1, min(50, due_in)))
        except Exception as e:  # noqa: BLE001  (network drop, laptop waking up, ...)
            log(f"Loop error, retrying in 10s: {e}")
            time.sleep(10)


def cmd_setup(cfg):
    cfg_file = load_json(CONFIG_PATH, {})
    token = input("Paste your bot token from @BotFather: ").strip()
    cfg["telegram_bot_token"] = token
    me = tg(cfg, "getMe")
    print(f"Token OK: bot @{me['username']}")
    print(f"Now open Telegram, search @{me['username']}, press START (or send any message).")
    print("Waiting up to 3 minutes...")
    state = load_json(STATE_PATH, {})
    deadline = time.time() + 180
    chat = None
    while time.time() < deadline and not chat:
        for u in tg(cfg, "getUpdates", offset=state.get("tg_offset", 0), timeout=20):
            state["tg_offset"] = u["update_id"] + 1
            m = u.get("message")
            if m and m.get("chat", {}).get("type") == "private":
                chat = m["chat"]
    if not chat:
        print("Didn't see a message. Run setup again after messaging the bot.")
        sys.exit(1)
    for k in ("whatsapp_phone", "callmebot_apikey"):
        cfg_file.pop(k, None)
    cfg_file.update({"telegram_bot_token": token, "telegram_chat_id": str(chat["id"]),
                     "owner_id": str(chat["id"])})

    print("\nWhich QFX is your favourite? It gets the 🚨 alert. (Change it later with `cinema <ID>`.)")
    for i, n in CINEMAS.items():
        print(f"  {i:>2}  {n}")
    pick = input("Cinema ID (Enter = no favourite, treat all the same): ").strip()
    while pick and pick not in CINEMAS:
        pick = input("Not a valid ID, try again (or Enter to skip): ").strip()
    cfg_file["priority_cinemas"] = {pick: CINEMAS[pick]} if pick else {}
    cfg_file["only_priority"] = bool(pick) and input(
        "Only alert for this cinema and ignore the rest? (y/N): ").strip().lower().startswith("y")
    cfg["priority_cinemas"] = cfg_file["priority_cinemas"]

    save_json(CONFIG_PATH, cfg_file)
    os.chmod(CONFIG_PATH, 0o600)
    save_json(STATE_PATH, state)
    cfg.update(cfg_file)
    print(f"Connected to {chat.get('first_name', 'you')}. Sending a test message...")
    fav = ", ".join(cfg["priority_cinemas"].values())
    telegram(cfg, "✅ QFX watcher connected! I'll ping you here the moment "
                  "Avengers: Doomsday booking opens on QFX"
                  + (f" ({fav} flagged 🚨)." if fav else ".")
                  + "\n\nTry /cinema to change your favourite, or /status.")


def cmd_ack(cfg):
    state = load_json(STATE_PATH, {"acked": []})
    try:
        open_cinemas, _, _ = check(cfg)
    except Exception as e:  # noqa: BLE001
        log(f"Couldn't reach QFX ({e}); acknowledging last seen cinemas instead")
        open_cinemas = state.get("last_open", {})
    if not open_cinemas:
        print("Nothing is open yet, so there is nothing to acknowledge. Still watching.")
        return
    ack_cinemas(state, open_cinemas)
    save_json(STATE_PATH, state)
    print("You'll only be alerted again if booking opens at a cinema not listed above.")


def cmd_cinema(args):
    ids = [a for a in args if not a.startswith("--")]
    if not ids or any(i not in CINEMAS for i in ids):
        print("Usage: qfx_watch.py cinema <ID> [<ID> ...] [--only]\n")
        for i, n in CINEMAS.items():
            print(f"  {i:>2}  {n}")
        sys.exit(2)
    cfg_file = load_json(CONFIG_PATH, {})
    cfg_file["priority_cinemas"] = {i: CINEMAS[i] for i in ids}
    cfg_file["only_priority"] = "--only" in args
    save_json(CONFIG_PATH, cfg_file)
    names = ", ".join(CINEMAS[i] for i in ids)
    if cfg_file["only_priority"]:
        print(f"Priority: {names}. You'll ONLY be alerted for these.")
    else:
        print(f"Priority: {names} (🚨). You'll still hear about other QFX cinemas too.")


def cmd_status(cfg):
    open_cinemas, dates, title = check(cfg)
    state = load_json(STATE_PATH, {})
    print(f"{title}: {'OPEN' if open_cinemas else 'not bookable yet'}")
    for c, n in open_cinemas.items():
        star = "⭐" if c in cfg["priority_cinemas"] else "  "
        ack = "(acked)" if c in state.get("acked", []) else ""
        print(f"  {star} {n} {ack}")
    if dates:
        print("  Dates:", ", ".join(dates))
    print("Telegram:", "connected" if telegram_ready(cfg) else "NOT set up (run: setup)")
    print("Last scheduled check:", state.get("last_check", "never"))


def main():
    os.makedirs(HOME, exist_ok=True)
    cfg = load_config()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "loop":
        cmd_loop()
    elif cmd == "run":
        cmd_run(cfg)
    elif cmd == "setup":
        cmd_setup(cfg)
    elif cmd == "ack":
        cmd_ack(cfg)
    elif cmd == "status":
        cmd_status(cfg)
    elif cmd == "test":
        alert(cfg, "✅ QFX watcher test",
              "If you see this, alerts work. Watching Avengers: Doomsday.", ack_button=True)
    elif cmd == "cinema":
        cmd_cinema(sys.argv[2:])
    elif cmd == "reset":
        state = load_json(STATE_PATH, {})
        state["acked"] = []
        save_json(STATE_PATH, state)
        print("Acknowledgements cleared.")
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main()
