import os
import json
import time
import signal
import asyncio
import subprocess
from modules.runner import run_script, confirm_and_run
from modules.llm import handle_llm_command
from modules.ai_media import handle_media_command
from modules.ai_voice import handle_voice_command, auto_listen, has_audio_attachment

LOGGING_FLAG = "/home/alon/secure-pi-bot/.logging_enabled"
LED_CTL = ["sudo", "-n", "/usr/local/bin/led_ctl"]
GFILE_ACTIVE = "/dev/shm/pi-bot/.gofile_active"
GFILE_KEEP = os.path.expanduser("~/.secrets/gofile_keep.txt")


def _read_active():
    try:
        with open(GFILE_ACTIVE) as f:
            return json.load(f)
    except Exception:
        return None


def _kill_active(active):
    if not active:
        return
    pid = active.get("pid")
    if not pid:
        return
    try:
        os.kill(int(pid), signal.SIGTERM)
    except (ProcessLookupError, ValueError, PermissionError):
        pass
    except Exception:
        pass


def _gofile_repo_from_ref(rest):
    """Normalize a gofile ref to its keep-alive key.
    HF model: 'ollama run hf.co/OWNER/REPO:TAG' -> 'OWNER/REPO'.
    Direct URL: 'https://...' -> the full URL (matches the source_url key the
    mirror auto-opts in for direct-link mirrors)."""
    toks = [t for t in rest.strip().split() if t]
    while toks and toks[0].lower() in ("ollama", "run", "pull"):
        toks.pop(0)
    if not toks:
        return ""
    ref = " ".join(toks).strip()
    if ref.lower().startswith(("http://", "https://")):
        return ref
    ref = ref.replace("https://huggingface.co/", "").replace("hf.co/", "")
    first = ref.split()[0] if ref.split() else ref
    return first.split(":")[0].strip()


async def confirm_power_action(client, message, action_name, script_name, description, script_timeout=45):
    """Confirm a reboot/shutdown. If a /gofile download is in flight, offer to
    cancel it or wait for it to finish instead of rebooting mid-download."""
    active = _read_active()
    if active:
        dl = f"{active.get('ref', '?')} (started {active.get('started', '?')})"
        prompt = (f"[{action_name.upper()} - DOWNLOAD IN PROGRESS]\n{description}\n"
                  f"A mirror download is running: {dl}.\n"
                  f"\u2705 Cancel download & {action_name} now\n"
                  f"\u23f3 Wait for it to finish, then {action_name} (up to 30 min)\n"
                  f"\u274c Abort")
        emojis = ["\u2705", "\u23f3", "\u274c"]
        timeout = 120
    else:
        prompt = (f"[{action_name.upper()} - CONFIRMATION REQUIRED]\n{description}\n"
                  f"React with \u2705 to confirm or \u274c to cancel. Timeout: 30s.")
        emojis = ["\u2705", "\u274c"]
        timeout = 30
    cm = await message.channel.send(prompt)
    for e in emojis:
        await cm.add_reaction(e)

    def check(reaction, user):
        return (user.id == message.author.id and reaction.message.id == cm.id
                and str(reaction.emoji) in emojis)

    try:
        reaction, _ = await client.wait_for("reaction_add", timeout=timeout, check=check)
        choice = str(reaction.emoji)
    except asyncio.TimeoutError:
        await message.channel.send(f"{action_name} timed out. Cancelled.")
        return

    if choice == "\u274c":
        await message.channel.send(f"{action_name} cancelled.")
        return

    if active and choice == "\u23f3":
        await message.channel.send(f"Waiting for the download to finish, then {action_name}...")
        deadline = time.time() + 30 * 60
        while time.time() < deadline:
            await asyncio.sleep(30)
            if _read_active() is None:
                break
        if _read_active() is not None:
            await message.channel.send("Download still running after 30 min. Cancelling it and proceeding.")
            _kill_active(_read_active())
            await asyncio.sleep(3)
    elif active and choice == "\u2705":
        await message.channel.send(f"Cancelling download and {action_name}...")
        _kill_active(_read_active())
        await asyncio.sleep(3)

    await message.channel.send(f"{action_name} confirmed. Executing...")
    await run_script(message, script_name, "", timeout=script_timeout)

def _led_ctl(mode):
    return subprocess.run(LED_CTL + [mode], capture_output=True, text=True, timeout=10)


# Single source of truth for /help. Add a command here and it shows up
# automatically -- no more hand-editing a formatted string. Rendering pads
# each section's usage column so the dashes stay aligned for free.
HELP_SECTIONS = [
    ("System & Power", [
        ("/test", "Pipeline check (returns 8)"),
        ("/nmap", "Scan the whole WiFi network (host discovery)"),
        ("/status", "Temp/CPU/RAM/IP/uptime"),
        ("/fastfetch", "Pretty system summary"),
        ("/restart (/reboot)", "Reboot Pi (requires confirmation)"),
        ("/shutdown", "Power off Pi (requires confirmation)"),
        ("/cooldown", "Stop non-essential services to shed heat"),
    ]),
    ("Thermal / Fan / LEDs", [
        ("/fanreport", "Show fan activation log"),
        ("/leds on|off|auto", "Lights on/off until reboot (off = dark for your sleep) / auto"),
        ("/leds", "Show LED mode + SSH grace state"),
    ]),
    ("Diagnostics", [
        ("/diag", "Network + SSH + WiFi diagnostics"),
        ("/boot", "Boot/reboot history + skip-cause diagnosis"),
        ("/diskhealth", "SD card health (dmesg, read-only, smart)"),
        ("/integrity", "Verify deployed scripts match GitHub (origin/main)"),
        ("/logs <name> [n]", "Tail any log file (/logs to list)"),
    ]),
    ("Security", [
        ("/lynis", "Run Lynis security audit now"),
    ]),
    ("Reports & API", [
        ("/weeklyreport", "Post weekly summary now"),
        ("/weeklyreport start|stop", "Enable/disable scheduled weekly reports"),
        ("/apifails", "API call failure rate (last 7 days)"),
    ]),
    ("Config / Profile / Toggles", [
        ("/parameters", "Current toggle/setting values (aliases /params, /paramters)"),
        ("/profile", "Show CPU performance profile"),
        ("/setprofile restricted|unlimited", "Switch CPU profile"),
        ("/logging start|stop", "Toggle system logger"),
        ("/updates start|stop", "Pause or resume automatic apt upgrade + reboot"),
        ("/bootpause", "Skip ALL lab autostart on next boot (cron off, bot minimal)"),
        ("/bootresume", "Restore crontab + clear skip flag (then /restart)"),
    ]),
    ("Alerts & Location", [
        ("/alerts", "Current Home Front Command alerts + your location filter"),
        ("/setlocation <place|off>", "Alert area filter, e.g. ramat gan (or Hebrew); off = all Israel"),
        ("/shabbat", "Shabbat times for Ramat Gan + weekly post state"),
        ("/shabbat now", "Post this week's Shabbat times right now"),
        ("/shabbat on|off", "Toggle the automatic Friday 09:00 post (catch-up if the Pi was off)"),
    ]),
    ("Proxy", [
        ("/proxy", "Proxy pool status"),
        ("/proxy refresh", "Re-fetch + test free proxies"),
    ]),
    ("Gofile", [
        ("/gofile keep <ref>", "Opt a mirror into auto keep-alive (fake-download every 6h)"),
        ("/gofile forget <ref>", "Stop maintaining a mirror"),
        ("/gofile keeplist", "List maintained mirrors"),
        ("/gofile check", "Ping Gofile to see which mirrored files are still alive"),
    ]),
    ("AI Gateway (FreeLLMAPI)", [
        ("/llm", "Gateway status (service, keys, model)  |  /llm help for all"),
        ("/llm start|stop|restart", "Control the gateway service"),
        ("/llm model [name]", "Show/set routing (auto, auto:fast, auto:smart)"),
        ("/llm on|off", "Use the gateway, or Gemini only"),
        ("/vision <question>", "Attach an image and ask about it (vision model)"),
        ("/imagine <prompt>", "Generate an image (image-output model)"),
        ("(voice message)", "Send a voice recording; the Pi hears it and replies with voice"),
        ("/say <text>", "Pi speaks the text as an audio message"),
    ]),
    ("AI Agent", [
        ("/aiact on|off", "Let /aidebug execute controlled fixes (restart, profile, cooldown)"),
        ("/autofix on|off", "Auto-restart allowlisted failed services"),
        ("/aimemory", "Show the AI's saved notes (facts, issues, fixes)"),
        ("/aimemory clear", "Wipe the AI memory"),
    ]),
    ("Core (Rust)", [
        ("/core", "Rust core status (binary, daemon heartbeat, cron ownership)"),
        ("/core build", "Build + install the Rust core (installs Rust once if missing)"),
        ("/core install", "Build, then hand the periodic jobs to the resident daemon"),
        ("/core uninstall", "Stop the daemon and give the jobs back to cron"),
    ]),
    ("Advanced", [
        ("/aidebug <question>", "Conversational AI diagnostic (via the /llm gateway)"),
        ("/sync", "Pull latest from the repo, update Minecraft, reboot"),
        ("/sync no-reboot", "Same, but skip the reboot"),
        ("/sync dry-run", "Fetch + list what would change (no write, no reboot)"),
        ("/gofile [min] [tor] <model|URL>", "Mirror a HF model OR any direct URL to Gofile (streamed, RAM-only). [min] = progress interval; [tor] = download via Tor. e.g. /gofile 10 ollama run hf.co/OWNER/REPO:Q4_K_M | /gofile tor https://x/f.bin"),
        ("/syncinfo", "When GitHub repo was last updated + when /sync last ran"),
    ]),
]

HELP_FOOTER = (
    "Side channels: #adguard -> /adguard help | #vpn -> /vpn help | #minecraft -> /mc help\n"
    "/help                 - This message"
)


def _render_help():
    lines = ["Available commands:"]
    for title, items in HELP_SECTIONS:
        lines.append("")
        lines.append(f"== {title} ==")
        w = max(len(u) for u, _ in items)
        for usage, desc in items:
            lines.append(f"{usage.ljust(w)} - {desc}")
    lines.append("")
    lines.append(HELP_FOOTER)
    return "\n".join(lines)


async def handle_reactive_command(client, message):
    content = message.content.strip().lower()
    raw = message.content.strip()

    # A voice message / audio recording in the channel is heard automatically —
    # no command needed (Discord sends voice messages as their own message).
    if has_audio_attachment(message):
        await auto_listen(client, message)
        return

    if content == "/llm" or content.startswith("/llm "):
        await handle_llm_command(client, message)

    elif content.startswith(("/vision", "/imagine")):
        await handle_media_command(client, message)

    elif content.startswith("/say"):
        await handle_voice_command(client, message)

    elif content == "/test":
        await run_script(message, "test_reply.py", "Testing deploy pipeline...")

    elif content == "/nmap":
        await run_script(message, "net_scan.py", "Scanning the local WiFi network (this can take a minute)...", timeout=180)

    elif content == "/status":
        await run_script(message, "status.py", "Querying system status...")

    elif content == "/cooldown":
        await run_script(message, "cooldown.py", "Running thermal cooldown...")

    elif content in ("/restart", "/reboot"):
        await confirm_power_action(client, message, "Reboot", "restart.py", "This will restart the Pi immediately.")

    elif content == "/shutdown":
        await confirm_power_action(client, message, "Shutdown", "shutdown.py", "This will power off the Pi. Physical access required to turn it back on.")

    elif content == "/fanreport":
        await run_script(message, "fan_report.py", "Reading fan log...")

    elif content == "/apifails":
        await run_script(message, "api_fail_report.py", "Reading API failure log (last 7d)...")

    elif content == "/lynis":
        await run_script(message, "lynis_report.py", "Running Lynis audit (this can take a couple minutes)...", timeout=240)

    elif content == "/profile":
        await run_script(message, "profile_status.py", "Checking current performance profile...")

    elif content == "/setprofile restricted":
        await run_script(message, "set_profile_restricted.py", "Applying restricted profile...")
        await run_script(message, "update_bot_status.py", "")

    elif content == "/setprofile unlimited":
        await run_script(message, "set_profile_unlimited.py", "Applying unlimited profile...")
        await run_script(message, "update_bot_status.py", "")

    elif content == "/weeklyreport":
        await run_script(message, "weekly_report.py", "Generating weekly report...", args=["--force"])

    elif content == "/weeklyreport stop":
        open("/home/alon/secure-pi-bot/.weekly_report_disabled", "w").close()
        await message.channel.send("Weekly report disabled. Scheduled reports will not run.")

    elif content == "/weeklyreport start":
        try:
            os.remove("/home/alon/secure-pi-bot/.weekly_report_disabled")
        except FileNotFoundError:
            pass
        await message.channel.send("Weekly report enabled. Next scheduled report will run normally.")

    elif content == "/logging start":
        open(LOGGING_FLAG, "w").close()
        await message.channel.send("Logging enabled.")

    elif content == "/logging stop":
        try:
            os.remove(LOGGING_FLAG)
        except FileNotFoundError:
            pass
        await message.channel.send("Logging disabled.")

    elif content == "/fastfetch":
        try:
            result = subprocess.run(
                ["fastfetch", "--logo", "none"],
                capture_output=True, text=True, timeout=10
            )
            output = (result.stdout or result.stderr or "No output.").strip()[:1900]
            await message.channel.send(output)
        except FileNotFoundError:
            await message.channel.send("fastfetch not installed. Run: sudo apt install fastfetch")
        except Exception as e:
            await message.channel.send(f"Error: {e}")

    elif content == "/updates stop":
        open("/home/alon/secure-pi-bot/.updates_disabled", "w").close()
        await message.channel.send("Automatic updates PAUSED. The weekly maintenance (Sun 03:00) will skip apt upgrade + reboot (logs, audit, service-check still run). /updates start to resume.")

    elif content == "/updates start":
        try:
            os.remove("/home/alon/secure-pi-bot/.updates_disabled")
        except FileNotFoundError:
            pass
        await message.channel.send("Automatic updates RESUMED. Next weekly maintenance (Sun 03:00) will run apt upgrade + reboot as normal.")

    elif content == "/aiact on":
        open("/home/alon/secure-pi-bot/.ai_actions_enabled", "w").close()
        await message.channel.send("AI write actions ENABLED. /aidebug can now restart services, set profiles, toggle logging, run cooldown. Max 6 actions per session.")

    elif content == "/aiact off":
        try:
            os.remove("/home/alon/secure-pi-bot/.ai_actions_enabled")
        except FileNotFoundError:
            pass
        await message.channel.send("AI write actions disabled. /aidebug is diagnose-only.")

    elif content == "/autofix on":
        open("/home/alon/secure-pi-bot/.autoremediate", "w").close()
        await message.channel.send("Auto-remediation ENABLED. Allowlisted failed services will be restarted once automatically.")

    elif content == "/autofix off":
        try:
            os.remove("/home/alon/secure-pi-bot/.autoremediate")
        except FileNotFoundError:
            pass
        await message.channel.send("Auto-remediation disabled. Failed services will trigger a diagnosis only, no auto-restart.")

    elif content == "/aimemory":
        await run_script(message, "ai_memory.py", "Reading AI memory...", args=["--show"], timeout=10)

    elif content == "/aimemory clear":
        await run_script(message, "ai_memory.py", "Clearing AI memory...", args=["--clear"], timeout=10)

    elif raw.lower().startswith("/gofile keep "):
        repo = _gofile_repo_from_ref(raw[len("/gofile keep "):])
        if not repo:
            await message.channel.send("Usage: /gofile keep <ref>\nExample: /gofile keep hf.co/OWNER/REPO:Q4_K_M")
        else:
            try:
                os.makedirs(os.path.dirname(GFILE_KEEP), exist_ok=True)
                cur = set()
                try:
                    with open(GFILE_KEEP) as f:
                        cur = {l.strip() for l in f if l.strip()}
                except OSError:
                    pass
                cur.add(repo)
                with open(GFILE_KEEP, "w") as f:
                    f.write("\n".join(sorted(cur)) + "\n")
                await message.channel.send(f"Opted in to keep-alive: {repo}\nThe 6h cron will fake-download it from Gofile so it isn't deleted. /gofile forget {repo} to stop.")
            except OSError as e:
                await message.channel.send(f"Could not write keep list: {e}")

    elif raw.lower().startswith("/gofile forget "):
        repo = _gofile_repo_from_ref(raw[len("/gofile forget "):])
        if not repo:
            await message.channel.send("Usage: /gofile forget <ref>")
        else:
            cur = set()
            try:
                with open(GFILE_KEEP) as f:
                    cur = {l.strip() for l in f if l.strip()}
            except OSError:
                pass
            cur.discard(repo)
            try:
                with open(GFILE_KEEP, "w") as f:
                    f.write("\n".join(sorted(cur)) + ("\n" if cur else ""))
                await message.channel.send(f"Stopped maintaining: {repo}")
            except OSError as e:
                await message.channel.send(f"Could not update keep list: {e}")

    elif content == "/gofile keeplist":
        try:
            with open(GFILE_KEEP) as f:
                kept = [l.strip() for l in f if l.strip()]
            await message.channel.send("Maintained models:\n" + ("\n".join(kept) if kept else "(none)"))
        except OSError:
            await message.channel.send("No models opted in for keep-alive yet.")

    elif content == "/gofile check":
        await run_script(message, "gofile_check.py", "Checking which Gofile mirrors are still alive...", timeout=120)

    elif raw.lower().startswith("/setlocation "):
        loc = raw[len("/setlocation "):].strip()
        await run_script(message, "pikud_alerts.py", "", args=["--set-location", loc], timeout=15)

    elif content == "/alerts":
        await run_script(message, "pikud_alerts.py", "", args=["--show"], timeout=20)

    elif content in ("/shabbat", "/shabbat status"):
        await run_script(message, "shabbat.py", "", args=["--status"], timeout=30)

    elif content == "/shabbat now":
        await run_script(message, "shabbat.py", "Posting this week's Shabbat times...", args=["--now"], timeout=30)

    elif content in ("/shabbat on", "/shabbat off"):
        await run_script(message, "shabbat.py", "", args=["--" + content.split()[1]], timeout=15)

    elif content in ("/proxy", "/proxy status"):
        await run_script(message, "proxy_pool.py", "", args=["--status"], timeout=15)

    elif content == "/proxy refresh":
        await run_script(message, "proxy_pool.py", "Refreshing proxy pool (testing candidates, ~1-2 min)...", args=["--refresh"], timeout=240)

    elif raw.lower().startswith("/gofile "):
        tokens = raw[len("/gofile "):].strip().split()
        progress = None
        if tokens and tokens[0].isdigit():
            progress = tokens.pop(0)
        use_tor = False
        if tokens and tokens[0].lower() == "tor":
            use_tor = True
            tokens.pop(0)
        if not tokens:
            await message.channel.send("Usage: /gofile [minutes] [tor] <model-or-URL>\nExamples:\n  /gofile 10 ollama run hf.co/OWNER/REPO:Q4_K_M\n  /gofile https://example.com/file.bin\n  /gofile 5 tor https://example.com/file.bin\n(minutes = progress interval; tor = download source through Tor; always reports start/fail/done)")
        else:
            args = []
            if progress is not None:
                args += ["--progress", progress]
            if use_tor:
                args += ["--tor"]
            args += ["--channel", str(message.channel.id)]
            args += tokens
            await run_script(message, "gofile_mirror.py", "", args=args, timeout=10800)

    elif raw.lower().startswith("/aidebug "):
        rest = raw[9:].strip()
        if rest:
            # Tokens are passed individually so the script can consume model
            # and on-demand tool prefixes (e.g. "gemini-3.5-flash lynis")
            await run_script(message, "ai_debug.py", "Thinking...", args=rest.split(), timeout=300)
        else:
            await message.channel.send("Usage: /aidebug <question>\n(Answers come from the /llm gateway; check it with /llm.)")

    elif content == "/boot":
        await run_script(message, "boot_diag.py", "Checking boot/reboot history...", timeout=30)

    elif content in ("/parameters", "/params", "/paramters"):
        await run_script(message, "params.py", "Listing current parameters...", timeout=15)

    elif content == "/sync":
        await confirm_power_action(client, message, "Sync", "pi_deploy.py", "This pulls the latest code from the repo, updates Minecraft, and reboots the Pi.", script_timeout=900)

    elif content in ("/sync no-reboot", "/sync config", "/sync dry-run"):
        if content == "/sync dry-run":
            await run_script(message, "pi_deploy.py", "Dry-run: fetching + listing what would change (no write, no reboot)...", args=["--dry-run"], timeout=120)
        else:
            await run_script(message, "pi_deploy.py", "Pulling latest from the repo + updating Minecraft (no reboot)...", args=["--no-reboot"], timeout=900)

    elif content in ("/syncinfo", "/deployinfo"):
        await run_script(message, "deploy_info.py", "Checking deploy status...", timeout=30)

    elif content == "/bootpause":
        await run_script(message, "boot_pause.py", "Pausing lab autostart for next boot...")

    elif content == "/bootresume":
        await run_script(message, "boot_resume.py", "Resuming lab autostart...")

    elif content == "/leds off":
        r = _led_ctl("off")
        await message.channel.send("LEDs forced OFF until reboot (dark for your sleep). /leds auto to resume." if r.returncode == 0 else "Couldn't apply -- the one-time sudoers rule for /usr/local/bin/led_ctl isn't set. Run the 'LED CONTROL -- root helper + sudoers' block in setup-notes.txt (3 lines), then /leds off again.")

    elif content == "/leds on":
        r = _led_ctl("on")
        await message.channel.send("LEDs forced ON until reboot. /leds auto to resume." if r.returncode == 0 else "LEDs set on but couldn't apply now -- need /usr/local/bin/led_ctl in sudoers (see setup).")

    elif content == "/leds auto":
        r = _led_ctl("auto")
        await message.channel.send("LEDs back to automatic schedule (off 22:00-10:00 for your sleep; on for SSH + 1h grace)." if r.returncode == 0 else "LEDs back to auto but couldn't write override -- need /usr/local/bin/led_ctl in sudoers (see setup).")

    elif content in ("/leds", "/leds status"):
        await run_script(message, "led_status.py", "Reading LED state...", timeout=10)

    elif content == "/diag":
        await run_script(message, "netdiag.py", "Running network diagnostics...", timeout=30)

    elif content == "/diskhealth":
        await run_script(message, "disk_health.py", "Checking SD card health...", timeout=20)

    elif content == "/integrity":
        await run_script(message, "integrity_check.py", "Verifying deployed scripts vs GitHub...", timeout=60)

    elif content == "/logs" or raw.lower().startswith("/logs "):
        await run_script(message, "log_tail.py", "", args=raw.split()[1:], timeout=15)

    elif content == "/core":
        await run_script(message, "core_build.py", "", args=["--status"], timeout=15)

    elif content == "/core build":
        await run_script(message, "core_build.py", "Building the Rust core on the Pi (first build is the slow one)...", args=["--build"], timeout=1800)

    elif content == "/core install":
        await run_script(message, "core_build.py", "Building the core and moving the periodic jobs into its daemon...", args=["--install-daemon"], timeout=1800)

    elif content == "/core uninstall":
        await run_script(message, "core_build.py", "Stopping the daemon and returning the jobs to cron...", args=["--uninstall-daemon"], timeout=120)

    elif content == "/help":
        help_text = _render_help()
        for i in range(0, len(help_text), 1900):
            await message.channel.send(help_text[i:i + 1900])