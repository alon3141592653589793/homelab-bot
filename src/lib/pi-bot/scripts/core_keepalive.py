#!/usr/bin/env python3
"""Start the Rust core daemon unless its heartbeat is fresh.

cron runs this every 2 minutes (see crontab.txt). The daemon beats every 15s,
so a heartbeat older than STALE seconds means it died, or the Pi just booted and
nothing started it. Then the stale lock is cleared and a new daemon is started
detached from cron, so it survives this process exiting.

The threshold must stay below the cron interval: at 60s a dead daemon is back
within about two minutes, never four.

  python3 scripts/core_keepalive.py            # start it if it is not alive
  python3 scripts/core_keepalive.py --status   # report only, change nothing
"""
import os
import subprocess
import sys
import time

BOT = "/home/alon/secure-pi-bot"
BIN = f"{BOT}/bin/homelab-core"
SHM = "/dev/shm/pi-bot"
HEARTBEAT = f"{SHM}/core_daemon.heartbeat"
LOCK = f"{SHM}/core_daemon.lock"
LOG = f"{SHM}/core_daemon.log"
STALE = 60


def heartbeat_age():
    """Seconds since the daemon last beat, or None if it never has."""
    try:
        return int(time.time() - os.path.getmtime(HEARTBEAT))
    except OSError:
        return None


def start():
    os.makedirs(SHM, exist_ok=True)
    # Only reached when the heartbeat already says the daemon is dead, so a
    # leftover lock from that dead process can go.
    try:
        os.remove(LOCK)
    except OSError:
        pass
    with open(LOG, "a") as out:
        subprocess.Popen(
            [BIN, "daemon"],
            stdin=subprocess.DEVNULL,
            stdout=out,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    print("core_keepalive: heartbeat was stale, started the daemon")


def main():
    age = heartbeat_age()
    if age is not None and age < STALE:
        if "--status" in sys.argv:
            print(f"core_keepalive: daemon alive (heartbeat {age}s old)")
        return 0
    if "--status" in sys.argv:
        print("core_keepalive: daemon NOT running")
        return 1
    if not os.path.isfile(BIN):
        print(f"core_keepalive: {BIN} is missing -- run /core build first")
        return 1
    start()
    return 0


if __name__ == "__main__":
    sys.exit(main())