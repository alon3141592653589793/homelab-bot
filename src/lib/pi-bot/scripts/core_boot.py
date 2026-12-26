#!/usr/bin/env python3
"""Start the Rust core's daemon at boot.

Cron runs THIS instead of the binary directly. /dev/shm is a fresh tmpfs on
every boot, so a cron line ending in `>> /dev/shm/pi-bot/core_daemon.log`
fails with "Directory nonexistent" before the daemon ever runs -- and cron
never reports it. Creating the folders first removes that failure, and the
attempt is recorded on the SD card so it survives the next reboot.

  python3 scripts/core_boot.py     # what @reboot runs
"""
import os
import subprocess
import sys
import time

BOT = "/home/alon/secure-pi-bot"
BIN = f"{BOT}/bin/homelab-core"
SHM = "/dev/shm/pi-bot"
LOG = f"{BOT}/logs/core_boot.log"
LOCK = f"{SHM}/core_daemon.lock"


def note(line):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a") as f:
            f.write(line.rstrip("\n") + "\n")
    except OSError:
        pass


def running_pid():
    try:
        with open(LOCK) as f:
            pid = int(f.read().strip())
    except (OSError, ValueError):
        return None
    return pid if os.path.isdir(f"/proc/{pid}") else None


def main():
    os.makedirs(SHM, exist_ok=True)
    note(f"--- boot {time.strftime('%Y-%m-%d %H:%M:%S')}")

    pid = running_pid()
    if pid:
        note(f"daemon already running (pid {pid}) -- nothing to do")
        return 0

    if not os.path.isfile(BIN):
        note(f"binary missing: {BIN} -- /core build")
        return 1

    out = open(LOG, "a")
    try:
        subprocess.Popen(
            [BIN, "daemon"],
            stdin=subprocess.DEVNULL,
            stdout=out,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    finally:
        out.close()

    time.sleep(2)
    pid = running_pid()
    if pid:
        note(f"daemon started (pid {pid})")
        return 0
    note("daemon did NOT start -- see this log")
    return 1


if __name__ == "__main__":
    sys.exit(main())