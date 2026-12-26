// Source of truth = the real .py/.sh/.txt files under src/lib/pi-bot/.
// Each script's code is read from the real file at build time via the
// "pi-bot:<path>" virtual module (see piBotRaw() in vite.config.js), so the
// dashboard shows exactly what /sync deploys.
// Edit the real file under src/lib/pi-bot/, commit, push, /sync.

import mainPy from "pi-bot:main.py";
import reactivePy from "pi-bot:modules/reactive.py";
import runnerPy from "pi-bot:modules/runner.py";
import adguardPy from "pi-bot:modules/adguard.py";
import vpnPy from "pi-bot:modules/vpn.py";

import constantsPy from "pi-bot:scripts/constants.py";
import apiManagerPy from "pi-bot:scripts/api_manager.py";
import llmGatewayPy from "pi-bot:scripts/llm_gateway.py";
import llmCtlPy from "pi-bot:scripts/llm_ctl.py";
import llmInstallPy from "pi-bot:scripts/llm_install.py";
import llmModulePy from "pi-bot:modules/llm.py";
import aiMediaPy from "pi-bot:scripts/ai_media.py";
import aiMediaModulePy from "pi-bot:modules/ai_media.py";
import aiVoicePy from "pi-bot:scripts/ai_voice.py";
import aiVoiceModulePy from "pi-bot:modules/ai_voice.py";
import statusPy from "pi-bot:scripts/status.py";
import cooldownPy from "pi-bot:scripts/cooldown.py";
import restartPy from "pi-bot:scripts/restart.py";
import shutdownPy from "pi-bot:scripts/shutdown.py";
import systemLoggerPy from "pi-bot:scripts/system_logger.py";
import fanLoggerPy from "pi-bot:scripts/fan_logger.py";
import fanReportPy from "pi-bot:scripts/fan_report.py";
import compressLogsPy from "pi-bot:scripts/compress_logs.py";
import logSyncPy from "pi-bot:scripts/log_sync.py";
import outageDrainPy from "pi-bot:scripts/outage_drain.py";
import weeklyReportPy from "pi-bot:scripts/weekly_report.py";
import lynisReportPy from "pi-bot:scripts/lynis_report.py";
import lynisSnapshotPy from "pi-bot:scripts/lynis_snapshot.py";
import aiDebugPy from "pi-bot:scripts/ai_debug.py";
import apiFailReportPy from "pi-bot:scripts/api_fail_report.py";
import testAllPy from "pi-bot:scripts/test_all.py";
import bootDiagPy from "pi-bot:scripts/boot_diag.py";
import paramsPy from "pi-bot:scripts/params.py";
import netdiagPy from "pi-bot:scripts/netdiag.py";
import diskHealthPy from "pi-bot:scripts/disk_health.py";
import logTailPy from "pi-bot:scripts/log_tail.py";
import bootPausePy from "pi-bot:scripts/boot_pause.py";
import bootResumePy from "pi-bot:scripts/boot_resume.py";
import ledManagerPy from "pi-bot:scripts/led_manager.py";
import ledStatusPy from "pi-bot:scripts/led_status.py";
import cpuProfilePy from "pi-bot:scripts/cpu_profile.py";
import profileSchedulerPy from "pi-bot:scripts/profile_scheduler.py";
import setProfileRestrictedPy from "pi-bot:scripts/set_profile_restricted.py";
import setProfileUnlimitedPy from "pi-bot:scripts/set_profile_unlimited.py";
import profileStatusPy from "pi-bot:scripts/profile_status.py";
import updateBotStatusPy from "pi-bot:scripts/update_bot_status.py";
import gofileMirrorPy from "pi-bot:scripts/gofile_mirror.py";
import gofileKeepalivePy from "pi-bot:scripts/gofile_keepalive.py";
import shabbatPy from "pi-bot:scripts/shabbat.py";
import coreBuildPy from "pi-bot:scripts/core_build.py";
import coreKeepalivePy from "pi-bot:scripts/core_keepalive.py";
import coreMainRs from "pi-bot:rust/src/main.rs";
import coreStatusRs from "pi-bot:rust/src/status.rs";
import coreDelegateRs from "pi-bot:rust/src/delegate.rs";
import coreDaemonRs from "pi-bot:rust/src/daemon.rs";
import wireguardSetupPy from "pi-bot:scripts/wireguard_setup.py";
import piDeployPy from "pi-bot:scripts/pi_deploy.py";
import deployInfoPy from "pi-bot:scripts/deploy_info.py";
import integrityCheckPy from "pi-bot:scripts/integrity_check.py";
import testReplyPy from "pi-bot:scripts/test_reply.py";
import netScanPy from "pi-bot:scripts/net_scan.py";
import netScanAutoPy from "pi-bot:scripts/net_scan_auto.py";
import sshLoggerPy from "pi-bot:scripts/ssh_logger.py";
import aiActionsPy from "pi-bot:scripts/ai_actions.py";
import aiMemoryPy from "pi-bot:scripts/ai_memory.py";
import playitWatchdogPy from "pi-bot:scripts/playit_watchdog.py";
import mcDebugPy from "pi-bot:scripts/mc_debug.py";

import piMaintenanceSh from "pi-bot:root/pi-maintenance.sh";
import piAuditSh from "pi-bot:root/pi-audit.sh";
import piSystemFixesSh from "pi-bot:root/pi-system-fixes.sh";
import ledCtlPy from "pi-bot:root/led_ctl.py";
import piDeployRootSh from "pi-bot:root/pi_deploy_root.sh";

import crontabTxt from "pi-bot:crontab.txt";
import deployManifestTxt from "pi-bot:deploy_manifest.txt";
import depsCheckPy from "pi-bot:scripts/deps_check.py";
import dependenciesTxt from "pi-bot:dependencies.txt";
import setupNotesTxt from "pi-bot:setup-notes.txt";

const scripts = [
  {
    id: "main",
    filename: "main.py",
    path: "~/secure-pi-bot/main.py",
    description: "Bot entry point. Thermal monitoring (60s), failed services alerts (60s), presence sync (240s).",
    tags: ["discord", "bot", "listener"],
    code: mainPy,
  },
  {
    id: "reactive",
    filename: "reactive.py",
    path: "~/secure-pi-bot/modules/reactive.py",
    description: "Command router. Maps Discord /commands to scripts.",
    tags: ["router", "dispatcher"],
    code: reactivePy,
  },
  {
    id: "runner",
    filename: "runner.py",
    path: "~/secure-pi-bot/modules/runner.py",
    description: "Execution helpers. run_script runs a subprocess and sends output to Discord.",
    tags: ["runner", "confirmation", "discord"],
    code: runnerPy,
  },
  {
    id: "adguard",
    filename: "adguard.py",
    path: "~/secure-pi-bot/modules/adguard.py",
    description: "Discord command router for the #adguard channel. Drives the native AdGuardHome service: status/restart/stop/start/update/logs/test/version.",
    tags: ["router", "adguard", "dns", "discord"],
    code: adguardPy,
  },
  {
    id: "vpn",
    filename: "vpn.py",
    path: "~/secure-pi-bot/modules/vpn.py",
    description: "Discord command router for the #vpn channel. Drives the wg-easy Docker container (status/peers/logs/up/down/restart/port).",
    tags: ["router", "vpn", "wireguard", "docker", "discord"],
    code: vpnPy,
  },
  {
    id: "constants",
    filename: "constants.py",
    path: "~/secure-pi-bot/scripts/constants.py",
    description: "Shared constants imported by main.py and params.py so a value (e.g. the thermal alert threshold) lives in ONE place.",
    tags: ["constants", "shared"],
    code: constantsPy,
  },
  {
    id: "api-manager",
    filename: "api_manager.py",
    path: "~/secure-pi-bot/scripts/api_manager.py",
    description: "Cross-script API coordinator: rate limiting, critical-op locks (reboot waits), outage buffering/replay, and a 7-day rolling API call log.",
    tags: ["api", "ratelimit", "outage", "shutdown", "shared"],
    code: apiManagerPy,
  },
  {
    id: "llm-gateway",
    filename: "llm_gateway.py",
    path: "~/secure-pi-bot/scripts/llm_gateway.py",
    description: "FreeLLMAPI client. Routes AI calls through a self-hosted OpenAI-compatible router that pools ~34 free LLM providers (far more free requests than one Gemini key). Converts Gemini-style chat + tool calls to OpenAI format and back. Key from ~/.secrets/freellmapi_key; records the failure reason in LAST_ERROR (no Gemini fallback in ai_debug).",
    tags: ["ai", "freellmapi", "gateway", "openai-compatible", "api", "shared"],
    code: llmGatewayPy,
  },
  {
    id: "llm-ctl",
    filename: "llm_ctl.py",
    path: "~/secure-pi-bot/scripts/llm_ctl.py",
    description: "/llm backend: start/stop/restart/log the FreeLLMAPI service, save the unified key (chmod 600), set the routing model, switch the gateway on/off for the bot. Never echoes keys.",
    tags: ["llm", "freellmapi", "discord", "keys", "systemd"],
    code: llmCtlPy,
  },
  {
    id: "llm-install",
    filename: "llm_install.py",
    path: "~/secure-pi-bot/scripts/llm_install.py",
    description: "One-time NO-DOCKER installer/updater for FreeLLMAPI: checks Node, clones to ~/freellmapi, generates .env (ENCRYPTION_KEY once), builds, installs a systemd user service (127.0.0.1 only, 400MB cap) with linger so it starts at boot.",
    tags: ["llm", "freellmapi", "install", "systemd", "setup", "node"],
    code: llmInstallPy,
  },
  {
    id: "llm-module",
    filename: "llm.py",
    path: "~/secure-pi-bot/modules/llm.py",
    description: "Discord /llm command router. Auto-deletes messages that carry secrets (addkey/token/unified) before running llm_ctl.py.",
    tags: ["discord", "llm", "freellmapi", "module"],
    code: llmModulePy,
  },
  {
    id: "ai-media",
    filename: "ai_media.py",
    path: "~/secure-pi-bot/scripts/ai_media.py",
    description: "Vision + image generation via the FreeLLMAPI gateway. 'vision <url> [question]' sends an image to a vision model; 'imagine <prompt>' calls the gateway's /v1/images/generations and saves the PNG to /dev/shm (RAM). No model ids to maintain: the gateway auto-routes images to vision-capable models and picks from its own image-model pool.",
    tags: ["ai", "vision", "image", "freellmapi", "discord"],
    code: aiMediaPy,
  },
  {
    id: "ai-media-module",
    filename: "ai_media.py",
    path: "~/secure-pi-bot/modules/ai_media.py",
    description: "Discord /vision (attach an image + question) and /imagine (prompt -> image posted back) command handler.",
    tags: ["discord", "vision", "image", "module"],
    code: aiMediaModulePy,
  },
  {
    id: "ai-voice",
    filename: "ai_voice.py",
    path: "~/secure-pi-bot/scripts/ai_voice.py",
    description: "Voice messages via the FreeLLMAPI gateway. 'talk <audio url>' transcribes (/v1/audio/transcriptions), asks the AI for a short spoken-style answer, and speaks it (/v1/audio/speech); 'say <text>' just speaks. Audio is kept in /dev/shm (RAM). No model ids: needs a transcription + speech model enabled in the gateway dashboard (Models -> Audio).",
    tags: ["ai", "voice", "tts", "stt", "freellmapi", "discord"],
    code: aiVoicePy,
  },
  {
    id: "ai-voice-module",
    filename: "ai_voice.py",
    path: "~/secure-pi-bot/modules/ai_voice.py",
    description: "Discord auto-listen: any voice message / audio file sent in the channel is heard and answered with a voice reply (no command needed). /say <text> speaks text as an audio message.",
    tags: ["discord", "voice", "module"],
    code: aiVoiceModulePy,
  },
  {
    id: "status",
    filename: "status.py",
    path: "~/secure-pi-bot/scripts/status.py",
    description: "System metrics: temp, CPU, GPU, RAM, profile, IP, uptime, current time. No voltage. 0.5s CPU interval.",
    tags: ["status", "hardware", "psutil"],
    code: statusPy,
  },
  {
    id: "cooldown",
    filename: "cooldown.py",
    path: "~/secure-pi-bot/scripts/cooldown.py",
    description: "Stops non-essential services (nginx, lightdm, bluetooth, cups) to shed heat.",
    tags: ["thermal", "services"],
    code: cooldownPy,
  },
  {
    id: "restart",
    filename: "restart.py",
    path: "~/secure-pi-bot/scripts/restart.py",
    description: "Flushes logs, waits for critical ops, reboots via systemctl (polkit, no sudo).",
    tags: ["reboot"],
    code: restartPy,
  },
  {
    id: "shutdown",
    filename: "shutdown.py",
    path: "~/secure-pi-bot/scripts/shutdown.py",
    description: "Flushes logs, waits for critical ops, powers off via systemctl (polkit, no sudo).",
    tags: ["shutdown"],
    code: shutdownPy,
  },
  {
    id: "system-logger",
    filename: "system_logger.py",
    path: "~/secure-pi-bot/scripts/system_logger.py",
    description: "10-min cron logger. Temp to RAM. Warns on 90%+ RAM and disk I/O spikes. Failed services handled by bot.",
    tags: ["logging", "temperature", "warnings"],
    code: systemLoggerPy,
  },
  {
    id: "fan-logger",
    filename: "fan_logger.py",
    path: "~/secure-pi-bot/scripts/fan_logger.py",
    description: "Logs fan ON/OFF transitions to /dev/shm (RAM). 60s boot delay. No SD writes. Caps at 2000 lines. This Pi's fan is hardwired always-on.",
    tags: ["fan", "logging", "thermal"],
    code: fanLoggerPy,
  },
  {
    id: "ssh-logger",
    filename: "ssh_logger.py",
    path: "~/secure-pi-bot/scripts/ssh_logger.py",
    description: "1-min cron. Logs every SSH login / failed attempt / disconnect from /var/log/auth.log to /dev/shm (RAM, byte-offset tracked) + posts a compact digest to the report channel. Reads auth.log, or falls back to journald if it's missing/unreadable. If no source works it posts ONE message naming the exact cause + fix; the 'already warned' marker is kept on disk so it no longer repeats every boot. Detailed diagnostics -> /logs ssh_logger.",
    tags: ["ssh", "logging", "security", "auth"],
    code: sshLoggerPy,
  },
  {
    id: "ai-actions",
    filename: "ai_actions.py",
    path: "~/secure-pi-bot/scripts/ai_actions.py",
    description: "Controlled write-action executor for the AI agent. Validates each requested action (restart_service, set_profile, toggle_logging, cooldown) against an allowlist, executes it, logs to /dev/shm, and returns a result string. Gated by .ai_actions_enabled (/aiact on). Max 6 calls per /aidebug session.",
    tags: ["ai", "agent", "actions", "allowlist", "audit"],
    code: aiActionsPy,
  },
  {
    id: "mc-debug",
    filename: "mc_debug.py",
    path: "~/secure-pi-bot/scripts/mc_debug.py",
    description: "AI-assisted Minecraft server diagnostic (/mc debug). Runs a read-only tool-calling loop through the FreeLLMAPI gateway over a curated allowlist of LOCAL commands (server config, logs, ports, playit state, system vitals). Records every command + output into a transcript, then the AI summarizes the likely cause. Safeguards: read-only (no stop/restart/write), local only (only DNS-resolves the saved tunnel host, never connects to the playit relay to avoid DoS / IP-block), capped at 6 rounds / 10 calls.",
    tags: ["minecraft", "ai", "diagnostic", "freellmapi", "gateway", "tool-calling", "read-only"],
    code: mcDebugPy,
  },
  {
    id: "playit-watchdog",
    filename: "playit_watchdog.py",
    path: "~/secure-pi-bot/scripts/playit_watchdog.py",
    description: "Self-healing watchdog (every 2 min, offset from mc_watchdog). ALWAYS keeps the Minecraft server up when installed (unlike mc_watchdog which needs /mc 24/7 on) and restarts the playit.gg agent if its systemd service died. Needs the one-time sudoers entry in setup-notes for playit start; the check itself needs no sudo.",
    tags: ["minecraft", "playit", "watchdog", "cron", "self-heal"],
    code: playitWatchdogPy,
  },
  {
    id: "ai-memory",
    filename: "ai_memory.py",
    path: "~/secure-pi-bot/scripts/ai_memory.py",
    description: "Compact, bounded persistent memory for the AI agent. Stores structured notes (fact/issue/fix/note) in /dev/shm (RAM). Max 50 notes, 300 chars each. The AI reads relevant notes at session start and can add new ones via the remember/recall tools.",
    tags: ["ai", "agent", "memory", "ram"],
    code: aiMemoryPy,
  },
  {
    id: "fan-report",
    filename: "fan_report.py",
    path: "~/secure-pi-bot/scripts/fan_report.py",
    description: "Reads fan event log (RAM + disk) and outputs a plain-text summary for Discord.",
    tags: ["fan", "report", "discord"],
    code: fanReportPy,
  },
  {
    id: "compress-logs",
    filename: "compress_logs.py",
    path: "~/secure-pi-bot/scripts/compress_logs.py",
    description: "Called before reboot. Triggers log_sync.py to flush RAM logs to Google Sheets (NO SD writes).",
    tags: ["logging", "compression", "maintenance"],
    code: compressLogsPy,
  },
  {
    id: "log-sync",
    filename: "log_sync.py",
    path: "~/secure-pi-bot/scripts/log_sync.py",
    description: "Syncs RAM logs (system_log + fan_events) to Google Sheets via a GCP service account. Delta-sync by timestamp. Falls back to SD-card JSONL when keys are missing.",
    tags: ["logging", "gsheets", "sync", "ram"],
    code: logSyncPy,
  },
  {
    id: "outage-drain",
    filename: "outage_drain.py",
    path: "~/secure-pi-bot/scripts/outage_drain.py",
    description: "Every 5 min cron. Replays the SD-card outage buffer: re-appends queued Sheets rows to any worksheet. Successful items removed; failures stay queued.",
    tags: ["outage", "gsheets", "cron"],
    code: outageDrainPy,
  },
  {
    id: "weekly-report",
    filename: "weekly_report.py",
    path: "~/secure-pi-bot/scripts/weekly_report.py",
    description: "Weekly report (Israel-time keyed, ISO-week idempotent): temp, fan. Posts to Discord + appends a row to the 'Weekly Reports' worksheet. Warns Discord if the Sheet sync fails >1 day.",
    tags: ["report", "discord", "weekly"],
    code: weeklyReportPy,
  },
  {
    id: "lynis-report",
    filename: "lynis_report.py",
    path: "~/secure-pi-bot/scripts/lynis_report.py",
    description: "Manual Lynis security audit invoked by /lynis. Surfaces warnings, suggestions, hardening index, and test count from a quick scan.",
    tags: ["audit", "security", "lynis", "discord"],
    code: lynisReportPy,
  },
  {
    id: "lynis-snapshot",
    filename: "lynis_snapshot.py",
    path: "~/secure-pi-bot/scripts/lynis_snapshot.py",
    description: "Weekly Lynis snapshot. Score-only change detection; on a change runs AI diff (web search) and appends a row to 'Lynis Snapshots'. Falls back to local SD files when keys are missing.",
    tags: ["lynis", "audit", "gsheets", "versioning", "ai", "web-search", "score"],
    code: lynisSnapshotPy,
  },
  {
    id: "ai-debug",
    filename: "ai_debug.py",
    path: "~/secure-pi-bot/scripts/ai_debug.py",
    description: "Token-efficient, context-aware Pi diagnostic assistant + agent. Uses ONLY the FreeLLMAPI gateway (llm_gateway.py) -- no direct-Gemini fallback; on failure it prints the gateway's error. MANUAL (/aidebug), AUDIT (--audit, weekly), AUTO-ERROR (thermal/failed-service triggers). Only AUTO --web (lynis diff, Google Search) still calls Gemini directly. Tools: get_info + inspect_service (read-only diagnostics), remember + recall (compact memory in /dev/shm), and act (write actions: restart_service/set_profile/toggle_logging/cooldown, gated by /aiact on, manual mode only, max 6/session). Keys: ~/.secrets/freellmapi_key (required) + ~/.secrets/gemini_key (only for --web).",
    tags: ["ai", "debug", "gemini", "freellmapi", "tool-calling", "minified", "audit", "agent", "memory", "actions"],
    code: aiDebugPy,
  },
  {
    id: "api-fail-report",
    filename: "api_fail_report.py",
    path: "~/secure-pi-bot/scripts/api_fail_report.py",
    description: "/apifails report: per-provider failure counts + rate and a grand total over the last 7 days.",
    tags: ["api", "report", "discord", "rate"],
    code: apiFailReportPy,
  },
  {
    id: "test-all",
    filename: "test_all.py",
    path: "~/secure-pi-bot/scripts/test_all.py",
    description: "Full test harness invoked by /testall. Snapshots state, runs every script with PI_TEST_MODE=1 (skips cloud writes), streams results to #testing, restores state.",
    tags: ["test", "discord", "harness", "diagnostic", "stateful"],
    code: testAllPy,
  },
  {
    id: "boot-diag",
    filename: "boot_diag.py",
    path: "~/secure-pi-bot/scripts/boot_diag.py",
    description: "Remote boot/reboot forensics invoked by /boot. Prints last boot, uptime, .updates_disabled state, last upgrade, maintenance log, failed services, boot history, and boot errors.",
    tags: ["diagnostic", "boot", "reboot", "maintenance", "discord"],
    code: bootDiagPy,
  },
  {
    id: "params",
    filename: "params.py",
    path: "~/secure-pi-bot/scripts/params.py",
    description: "/parameters (aliases /params, /paramters). Lists the user-facing toggles and their CURRENT state. Read-only.",
    tags: ["status", "params", "config", "discord", "reference"],
    code: paramsPy,
  },
  {
    id: "netdiag",
    filename: "netdiag.py",
    path: "~/secure-pi-bot/scripts/netdiag.py",
    description: "Network + SSH + WiFi diagnostics for /diag: ip brief, wifi link + power_save, gateway, pings, listening ports, failed services, ssh journal.",
    tags: ["network", "diag", "ssh", "wifi"],
    code: netdiagPy,
  },
  {
    id: "disk-health",
    filename: "disk_health.py",
    path: "~/secure-pi-bot/scripts/disk_health.py",
    description: "SD-card health check for /diskhealth: df, dmesg mmc/I-O/read-only hits, root mount options (flags READ-ONLY), smartctl.",
    tags: ["disk", "sdcard", "health"],
    code: diskHealthPy,
  },
  {
    id: "log-tail",
    filename: "log_tail.py",
    path: "~/secure-pi-bot/scripts/log_tail.py",
    description: "Tail any log from Discord for /logs. Searches /dev/shm/pi-bot and ~/secure-pi-bot/logs. '/logs' alone lists available files. Path-traversal protected.",
    tags: ["logs", "tail", "discord"],
    code: logTailPy,
  },
  {
    id: "boot-pause",
    filename: "boot_pause.py",
    path: "~/secure-pi-bot/scripts/boot_pause.py",
    description: "/bootpause: back up + remove the crontab and set a .skip_autostart flag so main.py skips monitoring tasks. Bot stays up in minimal mode. Reverses with boot_resume.py.",
    tags: ["boot", "pause", "autostart", "maintenance", "safe-mode"],
    code: bootPausePy,
  },
  {
    id: "boot-resume",
    filename: "boot_resume.py",
    path: "~/secure-pi-bot/scripts/boot_resume.py",
    description: "/bootresume: restore the crontab from backup and clear the .skip_autostart flag. Reboot after to start the full lab.",
    tags: ["boot", "resume", "autostart", "maintenance"],
    code: bootResumePy,
  },
  {
    id: "led-manager",
    filename: "led_manager.py",
    path: "~/secure-pi-bot/scripts/led_manager.py",
    description: "Persistent LED scheduler (systemd root service). Priority: /leds override > SSH activity > day/night schedule. 'Sleep' = YOUR sleep (dark room), not the Pi sleeping.",
    tags: ["leds", "sleep", "ssh", "systemd", "daemon"],
    code: ledManagerPy,
  },
  {
    id: "led-status",
    filename: "led_status.py",
    path: "~/secure-pi-bot/scripts/led_status.py",
    description: "Reads the /leds override mode + actual LED brightness + SSH grace state for /leds status.",
    tags: ["leds", "status", "discord"],
    code: ledStatusPy,
  },
  {
    id: "cpu-profile",
    filename: "cpu_profile.py",
    path: "~/secure-pi-bot/scripts/cpu_profile.py",
    description: "The SINGLE sysfs writer for the CPU cpufreq files. Instant-exit when the desired freq already matches. Three intent markers, ONE writer.",
    tags: ["performance", "cpu", "writer", "shared"],
    code: cpuProfilePy,
  },
  {
    id: "profile-scheduler",
    filename: "profile_scheduler.py",
    path: "~/secure-pi-bot/scripts/profile_scheduler.py",
    description: "Every-minute cron. One call: cpu_profile.apply(desired_target()). No sysfs read/write here.",
    tags: ["performance", "scheduler", "cron"],
    code: profileSchedulerPy,
  },
  {
    id: "set-profile-restricted",
    filename: "set_profile_restricted.py",
    path: "~/secure-pi-bot/scripts/set_profile_restricted.py",
    description: "/setprofile restricted. Sets the manual override marker and applies restricted immediately via the single writer.",
    tags: ["performance", "thermal", "cpu"],
    code: setProfileRestrictedPy,
  },
  {
    id: "set-profile-unlimited",
    filename: "set_profile_unlimited.py",
    path: "~/secure-pi-bot/scripts/set_profile_unlimited.py",
    description: "/setprofile unlimited. Clears the manual override marker and applies unlimited immediately.",
    tags: ["performance", "cpu"],
    code: setProfileUnlimitedPy,
  },
  {
    id: "profile-status",
    filename: "profile_status.py",
    path: "~/secure-pi-bot/scripts/profile_status.py",
    description: "Reports active CPU profile by reading sysfs directly.",
    tags: ["performance", "status"],
    code: profileStatusPy,
  },
  {
    id: "update-bot-status",
    filename: "update_bot_status.py",
    path: "~/secure-pi-bot/scripts/update_bot_status.py",
    description: "Writes bot presence status to /dev/shm (RAM, not SD). main.py reads it every 4 min.",
    tags: ["discord", "status", "performance"],
    code: updateBotStatusPy,
  },
  {
    id: "gofile-mirror",
    filename: "gofile_mirror.py",
    path: "~/secure-pi-bot/scripts/gofile_mirror.py",
    description: "Cloud-to-cloud mirror of a HuggingFace model file -> Gofile (anti-censorship backup). Streams via /dev/shm tmpfs, sha256-verified, cross-checked against Gofile md5, then wiped. Resumable HTTP-Range download.",
    tags: ["gofile", "mirror", "huggingface", "anti-censorship", "integrity", "cloud"],
    code: gofileMirrorPy,
  },
  {
    id: "gofile-keepalive",
    filename: "gofile_keepalive.py",
    path: "~/secure-pi-bot/scripts/gofile_keepalive.py",
    description: "Keep-alive + integrity re-check for gofile-mirrored models. Streams from Gofile to /dev/null (traffic reset + re-hash) to prevent free-tier inactivity deletion and catch corruption.",
    tags: ["gofile", "keepalive", "integrity", "cron"],
    code: gofileKeepalivePy,
  },
  {
    id: "shabbat",
    filename: "shabbat.py",
    path: "~/secure-pi-bot/scripts/shabbat.py",
    description: "Weekly Shabbat candle-lighting + Havdalah times for Ramat Gan from the Hebcal API (no key). Cron runs hourly and self-gates: the post goes out Friday 09:00 once per week, and catches up at the next hour if the Pi was off at 09:00 (skipped once candle lighting has passed). /shabbat on|off toggles it, /shabbat now posts immediately, /shabbat shows whether this week already went out.",
    tags: ["shabbat", "alerts", "discord", "cron", "israel"],
    code: shabbatPy,
  },
  {
    id: "core-build",
    filename: "core_build.py",
    path: "~/secure-pi-bot/scripts/core_build.py",
    description: "/core — builds and installs the Rust core (homelab-core) on the Pi from the repo's rust/ folder, or reports whether cargo, the binary and the scripts are in place. No crates, so the build needs no network.",
    tags: ["rust", "core", "build", "cargo", "discord"],
    code: coreBuildPy,
  },
  {
    id: "core-keepalive",
    filename: "core_keepalive.py",
    path: "~/secure-pi-bot/scripts/core_keepalive.py",
    description: "Every-2-min cron safety net for the Rust core daemon. Reads the daemon's heartbeat in /dev/shm and, when it is older than 60s (crash, or a boot where @reboot never ran), clears the stale lock and starts the daemon detached. This is why the daemon comes back by itself after a reboot. --status only reports.",
    tags: ["rust", "core", "daemon", "cron", "self-heal", "keepalive"],
    code: coreKeepalivePy,
  },
  {
    id: "core-main",
    filename: "homelab-core (main.rs)",
    path: "~/secure-pi-bot/src/lib/pi-bot/rust/src/main.rs",
    description: "Rust core entry point: 'status' (native metrics), 'run <script>' (bridge to every Python script not ported yet), 'scripts', 'version', 'help'. Std only — no dependencies.",
    tags: ["rust", "core", "cli", "bridge"],
    code: coreMainRs,
  },
  {
    id: "core-status",
    filename: "homelab-core (status.rs)",
    path: "~/secure-pi-bot/src/lib/pi-bot/rust/src/status.rs",
    description: "Native system metrics for the Rust core: temp, CPU % (sampled /proc/stat), CPU freq, load, RAM, uptime and LAN IP — read from /proc and /sys, no psutil, no subprocesses.",
    tags: ["rust", "core", "status", "metrics", "performance"],
    code: coreStatusRs,
  },
  {
    id: "core-delegate",
    filename: "homelab-core (delegate.rs)",
    path: "~/secure-pi-bot/src/lib/pi-bot/rust/src/delegate.rs",
    description: "The migration bridge: 'homelab-core run <script>' executes scripts/<script>.py through python3 with the same output, so unported commands keep working while they move to Rust one at a time.",
    tags: ["rust", "core", "bridge", "python", "migration"],
    code: coreDelegateRs,
  },
  {
    id: "core-daemon",
    filename: "homelab-core (daemon.rs)",
    path: "~/secure-pi-bot/src/lib/pi-bot/rust/src/daemon.rs",
    description: "Resident scheduler: one process owns the frequent periodic jobs (fan_logger, led_schedule, profile_scheduler, ssh_logger, shabbat, net_scan_auto) instead of one cron line and one interpreter start-up each. Writes a heartbeat to /dev/shm, refuses to start twice, keeps each job's output in one capped RAM log. Jobs are a table (JOBS) — adding one is a single line.",
    tags: ["rust", "core", "daemon", "scheduler", "cron", "performance"],
    code: coreDaemonRs,
  },
  {
    id: "wireguard-setup",
    filename: "wireguard_setup.py",
    path: "~/secure-pi-bot/scripts/wireguard_setup.py",
    description: "One-time WireGuard VPN setup via Docker (wg-easy). Checks docker, enables IPv4 forwarding, writes wireguard/{.env,docker-compose.yml}, opens ufw, runs docker compose up.",
    tags: ["wireguard", "vpn", "docker", "setup", "install"],
    code: wireguardSetupPy,
  },
  {
    id: "pi-deploy",
    filename: "pi_deploy.py",
    path: "~/secure-pi-bot/scripts/pi_deploy.py",
    description: "Self-deploy (/sync). Pulls the repo (fetch + reset --hard), mirrors src/lib/pi-bot/{main.py,scripts,modules} into ~/secure-pi-bot runtime paths, installs root files from deploy_manifest.txt (only changed), reboots. One repo, one path.",
    tags: ["deploy", "github", "sync", "self-update", "reboot", "verify", "root"],
    code: piDeployPy,
  },
  {
    id: "test-reply",
    filename: "test_reply.py",
    path: "~/secure-pi-bot/scripts/test_reply.py",
    description: "/test -- pipeline check. Returns the literal 8 so a Discord reply confirms /sync pulled + deployed + ran the latest repo code.",
    tags: ["test", "deploy", "discord"],
    code: testReplyPy,
  },
  {
    id: "net-scan",
    filename: "net_scan.py",
    path: "~/secure-pi-bot/scripts/net_scan.py",
    description: "/nmap -- scan the whole local WiFi network (host discovery, -sn). Detects subnet from the default route, lists live hosts with IP/hostname/MAC/vendor. Uses sudo nmap for ARP; falls back to plain nmap.",
    tags: ["nmap", "network", "scan", "discord"],
    code: netScanPy,
  },
  {
    id: "net-scan-auto",
    filename: "net_scan_auto.py",
    path: "~/secure-pi-bot/scripts/net_scan_auto.py",
    description: "Auto stealthy network scan every 50h (cron hourly, self-gated). Polite -T2 host discovery. Saves every scan to logs/net_scans/. Reports NEW hosts not seen in the last 5 scans to Discord.",
    tags: ["nmap", "network", "scan", "cron", "stealth", "discord"],
    code: netScanAutoPy,
  },
  {
    id: "deploy-info",
    filename: "deploy_info.py",
    path: "~/secure-pi-bot/scripts/deploy_info.py",
    description: "/syncinfo (alias /deployinfo): when the GitHub repo was last updated (local HEAD vs remote) and when /sync last ran (from .deploy_state.json).",
    tags: ["deploy", "github", "sync", "status", "discord"],
    code: deployInfoPy,
  },
  {
    id: "integrity-check",
    filename: "integrity_check.py",
    path: "~/secure-pi-bot/scripts/integrity_check.py",
    description: "Monthly (1st of month) + /integrity. Verifies every deployed script byte-matches GitHub origin/main. Warns the alert channel on any modified/missing file; recommends /sync. State -> .integrity_state.json for /parameters.",
    tags: ["integrity", "github", "cron", "discord", "security"],
    code: integrityCheckPy,
  },
  {
    id: "maintenance",
    filename: "pi-maintenance.sh",
    path: "/usr/local/bin/pi-maintenance.sh",
    description: "Daily maintenance — flush logs, AdGuard, audit (Sun), service check. apt update+full-upgrade+autoremove + reboot only on Sun, CPU-throttled + thermal gates between steps.",
    tags: ["maintenance", "bash", "cron", "thermal", "throttled"],
    code: piMaintenanceSh,
  },
  {
    id: "pi-audit",
    filename: "pi-audit.sh",
    path: "/usr/local/bin/pi-audit.sh",
    description: "Weekly (Sunday) security audit called by pi-maintenance.sh. ClamAV + Rkhunter under nice/ionice. NO apt upgrades or reboot. Aborts if .maintenance_disabled is set.",
    tags: ["audit", "security", "bash", "maintenance"],
    code: piAuditSh,
  },
  {
    id: "system-fixes",
    filename: "pi-system-fixes.sh",
    path: "/usr/local/bin/pi-system-fixes.sh",
    description: "One-time Pi system fixes (run with sudo): repairs logrotate/ClamAV logger + enables ssh.service + AdGuardHome.service for auto-start. Idempotent.",
    tags: ["setup", "fix", "logrotate", "clamav", "services", "sudo"],
    code: piSystemFixesSh,
  },
  {
    id: "led-ctl",
    filename: "led_ctl.py",
    path: "/usr/local/bin/led_ctl",
    description: "Immediate LED control helper, run as root via sudoers (from /leds on|off|auto). Applies brightness to EVERY /sys/class/leds/* (incl. red PWR) and writes /dev/shm override (RAM -> cleared on reboot).",
    tags: ["leds", "root", "sudoers", "helper"],
    code: ledCtlPy,
  },
  {
    id: "pi-deploy-root",
    filename: "pi_deploy_root.sh",
    path: "/usr/local/bin/pi_deploy_root",
    description: "Root installer for /sync (NOPASSWD via sudoers). Copies listed files, validates sudoers fragments before copying, reloads systemd/udev, applies crontab. Backs up existing targets. Does NOT reboot.",
    tags: ["deploy", "root", "sudoers", "manifest", "bash"],
    code: piDeployRootSh,
  },
  {
    id: "deploy-manifest",
    filename: "deploy_manifest.txt",
    path: "~/secure-pi-bot/src/lib/pi-bot/deploy_manifest.txt",
    description: "List of files /sync installs OUTSIDE ~/secure-pi-bot (root-owned scripts + crontab). One '<src>\\t<target>' per line. Only files that CHANGED in the pull are reinstalled.",
    tags: ["deploy", "manifest", "config", "root", "reference"],
    code: deployManifestTxt,
  },
  {
    id: "deps-check",
    filename: "deps_check.py",
    path: "~/secure-pi-bot/scripts/deps_check.py",
    description: "Dependency check run automatically by /sync. Reads dependencies.txt and verifies every apt package, binary and python module; prints the exact install command for anything missing. Never installs anything (the bot has no sudo). Manual: python3 scripts/deps_check.py",
    tags: ["deps", "deploy", "check", "discord"],
    code: depsCheckPy,
  },
  {
    id: "dependencies",
    filename: "dependencies.txt",
    path: "~/secure-pi-bot/src/lib/pi-bot/dependencies.txt",
    description: "Every dependency the bot needs on the Pi, one '<kind>\\t<name>\\t<install-as>\\t<why>' per line: apt packages, binaries on PATH, and python modules. /sync checks this list.",
    tags: ["deps", "reference", "config"],
    code: dependenciesTxt,
  },
  {
    id: "crontab",
    filename: "crontab.txt",
    path: "~/secure-pi-bot/src/lib/pi-bot/crontab.txt",
    description: "Full crontab. Applied by /sync (deploy_manifest.txt @crontab) or: crontab <path>.",
    tags: ["cron", "reference"],
    code: crontabTxt,
  },
  {
    id: "setup",
    filename: "setup-notes.txt",
    path: null,
    description: "Setup guide (Option A): one-time Pi bootstrap, API key storage, udev/polkit/led rules, Google Sheets, Gofile, crontab, WireGuard.",
    tags: ["setup", "reference"],
    code: setupNotesTxt,
  },
];

export default scripts;