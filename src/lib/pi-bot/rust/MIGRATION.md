# Moving the bot core to Rust

> **Status: in progress.** The core is a registry-driven binary and its resident
> daemon is written; both need one `/core build` on the Pi (which needs Rust
> installed once). Nothing breaks while it is not built — cron and Python still
> run everything exactly as before.

## The shape

`homelab-core` is one std-only binary (no crates, so it builds on the Pi in
seconds with no network). Every command is **one row** in `COMMANDS` in
`main.rs`; help text is generated from that table. That is the point: adding or
changing a command is a single line plus its function, not a new file, a new
router branch and a new help string — which is what keeps future edits cheap.

| command | what it does |
| --- | --- |
| `homelab-core status` | temp, CPU %, CPU freq, load, RAM, uptime, LAN IP — straight from `/proc` and `/sys` |
| `homelab-core daemon` | resident scheduler for the frequent jobs (`--status`, `--once`) |
| `homelab-core run <script> [args]` | runs `scripts/<script>.py` through `python3 -u` (the bridge) |
| `homelab-core scripts` | lists what the bridge can reach |
| `homelab-core version` / `help` | — |

The bridge is what makes this incremental: every command not ported yet keeps
working, so commands move over one at a time and the bot never has a broken
window.

## The daemon (the actual reliability win)

Six cron lines each started a fresh Python interpreter every minute or hour
(`fan_logger`, `led_schedule`, `profile_scheduler`, `ssh_logger`, `shabbat`,
`net_scan_auto`). `homelab-core daemon` owns them from one process:

- one scheduler loop, no per-job cron spawn, no two jobs racing each other;
- staggered first runs so a boot is not hit by everything at once;
- a heartbeat in `/dev/shm` so `/core` can say whether it is alive (a stale
  heartbeat is reported, not silently ignored);
- one capped RAM log for every job's output (`core_daemon_jobs.log`, 512 KB);
- a pid lock, so it can never run twice.

Jobs are the `JOBS` table in `daemon.rs` — adding one is a single line.
Safety-critical work stays in cron on purpose: **pikud alerts** and the two
**watchdogs** are never routed through the daemon, so a problem here cannot
silence them.

Install / roll back, one command each:

```
/core install     # build, then move those six jobs into the daemon
/core uninstall   # stop the daemon, give the jobs back to cron
```

`/sync` re-applies the repo crontab, so if it puts the six lines back, run
`/core install` again — it is idempotent and keeps a backup at
`~/secure-pi-bot/.crontab.bak`.

The first `/core build` installs the Rust toolchain itself when it is missing
(minimal profile into `~/.cargo`, no sudo, a few minutes on a Pi), so there is no
manual setup step. It needs `curl` and a linker (`gcc`); both are already on the
Pi, and the script names the exact `apt install` line if either is absent.

Build/install by hand:

```
cd ~/secure-pi-bot/src/lib/pi-bot/rust && cargo build --release
mkdir -p ~/secure-pi-bot/bin && cp target/release/homelab-core ~/secure-pi-bot/bin/
```

## What is left

**Ported:** `status`, the command registry, the daemon, the bridge.

**Next, in order of value:**

1. **Pure-logic scripts** — `params`, `deploy_info`, `integrity_check`
   (hashing), `gofile_check`. Deterministic, easy to test, thin HTTP + string
   work in Python.
2. **`fan_logger` / `led_schedule` natively** — the daemon currently *spawns*
   these; porting them removes the last interpreter start-ups it causes.
3. **The Discord bot last** — `main.py` + `modules/` need a real crate
   (`serenity`), a network build and a much bigger binary. It touches every
   command, voice and the AI gateway, so it is the riskiest port with the least
   reliability gain.

## Honest trade-offs

- Rust is **more** code per feature, so the language itself does not lower
  future token cost. What lowers it is the registry plus one shared script
  contract: a ported command keeps the same CLI and the same output, so a change
  lands in one place instead of three.
- Python's cost here is process start-up and RAM, not throughput. The daemon
  fixes the start-up churn; the language alone does not.
- Anything still in Python keeps working, so the migration can stop at any phase
  without leaving the lab half-broken.
