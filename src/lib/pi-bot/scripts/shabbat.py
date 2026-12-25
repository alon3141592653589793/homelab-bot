#!/usr/bin/env python3
"""Weekly Shabbat times for Ramat Gan, posted to Discord.

Source: Hebcal Shabbat API (free, no API key). Candle lighting is 18 minutes
before sunset in Ramat Gan, Havdalah at tzeit.

The post is due Friday 09:00 (Asia/Jerusalem). Cron runs this script hourly and
it self-gates, so if the Pi was off at 09:00 the post goes out at the next hour
it is up -- as long as candle lighting has not passed yet and this week's post
has not already been sent (state: .shabbat_last.json, survives reboots).

CLI:
  python3 shabbat.py --notify      # cron: post once this week, only if enabled
  python3 shabbat.py --now         # post right now (ignores the schedule)
  python3 shabbat.py --on|--off    # enable / disable the automatic weekly post
  python3 shabbat.py --status      # toggle + whether this week's post went out

Toggle: /shabbat on|off  (marker .shabbat_disabled; absent = ON)
"""
import json
import os
import sys
from datetime import datetime

try:
    import requests
except ImportError:
    print("requests missing. pip3 install --user requests")
    sys.exit(1)

try:
    from dotenv import load_dotenv
    load_dotenv("/home/alon/secure-pi-bot/.env")
except Exception:
    pass

BOT = "/home/alon/secure-pi-bot"
CITY = "Ramat Gan"
TZID = "Asia/Jerusalem"
DISABLED = f"{BOT}/.shabbat_disabled"
STATE = f"{BOT}/.shabbat_last.json"
API = "https://www.hebcal.com/shabbat"
HEADERS = {"User-Agent": "pi-bot/shabbat"}

POST_WEEKDAY = 4   # Friday (Mon=0)
POST_HOUR = 9      # 09:00 local


# ---------------------------------------------------------------- toggle / state
def is_enabled():
    return not os.path.exists(DISABLED)


def set_enabled(on):
    if on:
        try:
            os.remove(DISABLED)
        except FileNotFoundError:
            pass
    else:
        open(DISABLED, "w").close()


def load_state():
    try:
        with open(STATE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(week, when):
    try:
        with open(STATE, "w") as f:
            json.dump({"week": week, "sent": when}, f)
    except OSError as e:
        print(f"Could not save Shabbat state: {e}")


def now_local():
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo(TZID))
    except Exception:
        return datetime.now().astimezone()


# ------------------------------------------------------------------- Hebcal
def fetch_times():
    params = {"cfg": "json", "geo": "city", "city": CITY,
              "tzid": TZID, "b": "18", "M": "on"}
    r = requests.get(API, params=params, headers=HEADERS, timeout=20)
    r.raise_for_status()
    return r.json()


def _hm(iso):
    """'2026-12-25T16:22:00+02:00' -> '16:22' (already Israel local time)."""
    return iso.split("T")[1][:5]


def _dow(iso):
    return datetime.fromisoformat(iso).strftime("%a")


def parse(data):
    out = {"parasha": None, "candles": None, "havdalah": None}
    for it in data.get("items", []):
        cat = it.get("category")
        if cat == "parashat" and not out["parasha"]:
            out["parasha"] = it.get("title", "").replace("Parashat ", "")
        elif cat == "candles" and not out["candles"]:
            out["candles"] = it.get("date")
        elif cat == "havdalah":
            out["havdalah"] = it.get("date")  # last one wins (yom tov runs)
    return out


def week_key(times, now):
    """Identifies the week a post belongs to: the candle-lighting date, else
    the ISO week."""
    if times.get("candles"):
        return times["candles"][:10]
    return now.strftime("%G-W%V")


def render(t):
    lines = ["🕯️ **Shabbat times — Ramat Gan**"]
    if t["parasha"]:
        lines.append(f"Parashat {t['parasha']}")
    if t["candles"]:
        begun = datetime.fromisoformat(t["candles"]) <= now_local()
        lines.append(f"Candle lighting: {_dow(t['candles'])} {_hm(t['candles'])}"
                     + (" (already begun)" if begun else ""))
    if t["havdalah"]:
        lines.append(f"Havdalah: {_dow(t['havdalah'])} {_hm(t['havdalah'])}")
    if not t["candles"] and not t["havdalah"]:
        lines.append("(Hebcal returned no times for this week)")
    lines.append("Shabbat shalom")
    return "\n".join(lines)


# ------------------------------------------------------------------- Discord
def post(text):
    token = os.getenv("DISCORD_BOT_TOKEN", "")
    ch = os.getenv("COMMAND_CHANNEL_ID", "")
    if not token or not ch:
        print("DISCORD_BOT_TOKEN / COMMAND_CHANNEL_ID missing in .env -- not posted.")
        return False
    url = f"https://discord.com/api/v10/channels/{int(ch)}/messages"
    hdr = {"Authorization": f"Bot {token}", "Content-Type": "application/json"}
    ok = False
    for chunk in [text[i:i + 1900] for i in range(0, len(text), 1900)]:
        try:
            r = requests.post(url, json={"content": chunk}, headers=hdr, timeout=10)
            ok = ok or r.status_code in (200, 201)
        except Exception as e:
            print(f"post failed: {e}")
    return ok


# ---------------------------------------------------------------------- gate
def due(times, now):
    """Should the scheduled post go out right now? Returns (bool, reason)."""
    if now.weekday() != POST_WEEKDAY:
        return False, "not Friday"
    if now.hour < POST_HOUR:
        return False, f"before {POST_HOUR:02d}:00"
    candles = times.get("candles")
    if candles:
        try:
            if now >= datetime.fromisoformat(candles):
                return False, "candle lighting already passed"
        except ValueError:
            pass
    key = week_key(times, now)
    last = load_state().get("week")
    if last == key:
        return False, f"already sent this week ({key})"
    return True, key


def main():
    args = sys.argv[1:]

    if "--on" in args:
        set_enabled(True)
        print("Shabbat times: ON -- posted every Friday 09:00 (catch-up later that day if the Pi was off).")
        return
    if "--off" in args:
        set_enabled(False)
        print("Shabbat times: OFF -- no automatic posts. /shabbat on to re-enable.")
        return

    notify = "--notify" in args
    if notify and not is_enabled():
        print("Shabbat times are OFF (.shabbat_disabled) -- skipping this week's post.")
        return

    try:
        times = parse(fetch_times())
    except Exception as e:
        print(f"Could not fetch Shabbat times from Hebcal: {e}")
        return
    text = render(times)
    now = now_local()

    if "--status" in args:
        key = week_key(times, now)
        sent = load_state()
        state = (f"sent {sent.get('sent', '?')}" if sent.get("week") == key
                 else "not sent yet")
        print(f"Automatic post (Fri {POST_HOUR:02d}:00): {'ON' if is_enabled() else 'OFF'}  (/shabbat on|off)")
        print(f"This week ({key}): {state}")
        print(text.replace("**", ""))
        return

    if "--now" in args:
        print(text.replace("**", ""))
        ok = post(text)
        if ok:
            save_state(week_key(times, now), now.isoformat(timespec="minutes"))
        print("posted" if ok else "NOT posted")
        return

    if not notify:
        print(text.replace("**", ""))
        return

    ok_to_send, key = due(times, now)
    if not ok_to_send:
        print(f"Not posting: {key}")
        return

    print(text.replace("**", ""))
    if post(text):
        save_state(key, now.isoformat(timespec="minutes"))
        print(f"posted (week {key})")
    else:
        print("NOT posted -- will retry next hour")


if __name__ == "__main__":
    main()