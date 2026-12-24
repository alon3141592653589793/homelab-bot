#!/usr/bin/env python3
"""Weekly Shabbat times for Ramat Gan, posted to Discord.

Source: Hebcal Shabbat API (free, no API key). Candle lighting is 18 minutes
before sunset in Ramat Gan, Havdalah at tzeit.

CLI:
  python3 shabbat.py --notify      # cron (Fri 21:00): post only if enabled
  python3 shabbat.py --now         # post right now (ignores the on/off toggle)
  python3 shabbat.py --on|--off    # enable / disable the automatic weekly post
  python3 shabbat.py --status      # show the toggle + this week's times, no post

Toggle: /shabbat on|off  (marker .shabbat_disabled in the repo dir; absent = ON)
"""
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

CITY = "Ramat Gan"
TZID = "Asia/Jerusalem"
DISABLED = "/home/alon/secure-pi-bot/.shabbat_disabled"
API = "https://www.hebcal.com/shabbat"
HEADERS = {"User-Agent": "pi-bot/shabbat"}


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


def render(t):
    lines = ["🕯️ **Shabbat times — Ramat Gan**"]
    if t["parasha"]:
        lines.append(f"Parashat {t['parasha']}")
    if t["candles"]:
        begun = datetime.fromisoformat(t["candles"]) <= datetime.now().astimezone()
        lines.append(f"Candle lighting: {_dow(t['candles'])} {_hm(t['candles'])}"
                     + (" (already begun)" if begun else ""))
    if t["havdalah"]:
        lines.append(f"Havdalah: {_dow(t['havdalah'])} {_hm(t['havdalah'])}")
    if not t["candles"] and not t["havdalah"]:
        lines.append("(Hebcal returned no times for this week)")
    lines.append("Shabbat shalom")
    return "\n".join(lines)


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


def main():
    args = sys.argv[1:]

    if "--on" in args:
        set_enabled(True)
        print("Shabbat times: ON -- posted every Friday 21:00.")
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

    if "--status" in args:
        print(f"Weekly Friday 21:00 post: {'ON' if is_enabled() else 'OFF'}  (/shabbat on|off)")
        print(text.replace("**", ""))
        return

    print(text.replace("**", ""))
    if notify or "--now" in args:
        print("posted" if post(text) else "NOT posted")


if __name__ == "__main__":
    main()