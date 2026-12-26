# Moving the bot core to Rust

> **Status: PARKED (2026-12).** Phase 0 is in the repo but not built — nothing on
> the Pi uses it, so it costs nothing while parked. `/core` only reports the
> missing toolchain. Resume by installing rustup once and running `/core build`.

## What "core" means now

`homelab-core` is a single std-only binary (no crates, so it builds on the Pi
in seconds with no network):

| command | what it does |
| --- | --- |
| `homelab-core status` | temp, CPU %, CPU freq, load, RAM, uptime, LAN IP — straight from `/proc` and `/sys` |
| `homelab-core run <script> [args]` | runs `scripts/<script>.py` through `python3 -u` (the bridge) |
| `homelab-core scripts` | lists what the bridge can reach |
| `homelab-core version` / `help` | — |

The bridge is the whole point: every command that has **not** been ported still
works, so commands move over one at a time and the bot never has a broken
window.

Build/install: `/core build` in Discord (`scripts/core_build.py`), or on the Pi:

```
cd ~/secure-pi-bot/src/lib/pi-bot/rust && cargo build --release
mkdir -p ~/secure-pi-bot/bin && cp target/release/homelab-core ~/secure-pi-bot/bin/
```

`/core` shows whether cargo, the binary and the scripts are in place.

## Phases

**Phase 0 — done.** Core binary, build/install path, delegation bridge,
native `status`. Python bot untouched.

**Phase 1 — the actual reliability win: one resident daemon.**
Today six cron entries each start a Python interpreter every minute/hour
(`system_logger`, `fan_logger`, `led_schedule`, `profile_scheduler`,
`mc_watchdog`, `playit_watchdog`). Move them into one `homelab-core daemon`
that wakes on a schedule in-process: no interpreter start-up, one log writer,
and failures surface in one place instead of six silent crons. This is where
the measurable gains are — not in the language itself.

**Phase 2 — pure-logic scripts.** `params`, `status`, `deploy_info`,
`integrity_check` (hashing), `gofile_check`. They are deterministic, easy to
test, and their Python versions are thin wrappers around HTTP + string work.

**Phase 3 — the Discord bot.** `main.py` + `modules/` on `serenity` (needs
crates and a network build on the Pi; expect a slow first compile and a much
larger binary). Do this last: it touches every command, voice, and the AI
gateway, so it is the riskiest port with the least reliability gain.

## Honest trade-offs

- Rust is **more** code per feature, so a rewrite raises future token cost
  rather than lowering it. What lowers cost is one command registry and one
  script contract (thin `main()` + shared helpers), which the bridge already
  starts: a ported command keeps the same CLI and output.
- Python's cost here is process start-up (~40-80 ms per cron tick) and RAM, not
  throughput. A daemon fixes both; the language alone does not.
- Anything still in Python keeps working, so the migration can stop at any
  phase without leaving the lab half-broken.
