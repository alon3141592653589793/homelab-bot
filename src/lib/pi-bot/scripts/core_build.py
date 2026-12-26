#!/usr/bin/env python3
"""Build / install the Rust core (homelab-core) on the Pi.

The Rust source lives in the repo at src/lib/pi-bot/rust/ (pulled by /sync).
This compiles it, installs the binary to ~/secure-pi-bot/bin/homelab-core and,
on request, hands the frequent cron jobs to the resident daemon.

  python3 core_build.py --status            # binary, toolchain, daemon heartbeat
  python3 core_build.py --build             # cargo build --release + install
  python3 core_build.py --install-daemon    # build, then move the jobs into the daemon
  python3 core_build.py --uninstall-daemon  # give the jobs back to cron

Discord: /core, /core build, /core install, /core uninstall
"""
import os
import shutil
import signal
import subprocess
import sys
import time

BOT = "/home/alon/secure-pi-bot"
RUST = f"{BOT}/src/lib/pi-bot/rust"
BIN_DIR = f"{BOT}/bin"
BIN = f"{BIN_DIR}/homelab-core"
SCRIPTS = f"{BOT}/scripts"
SHM = "/dev/shm/pi-bot"
HEARTBEAT = f"{SHM}/core_daemon.heartbeat"
LOCK = f"{SHM}/core_daemon.lock"
DAEMON_LOG = f"{SHM}/core_daemon.log"
CRONTAB_BAK = f"{BOT}/.crontab.bak"

# The jobs the daemon takes over. Anything safety-critical (pikud alerts) or
# self-healing (the watchdogs) stays in cron on purpose.
DAEMON_JOBS = (
    "fan_logger.py",
    "led_schedule.py",
    "profile_scheduler.py",
    "ssh_logger.py",
    "shabbat.py",
    "net_scan_auto.py",
)
DAEMON_MARK = "# [core] "
DAEMON_LINE = f"@reboot {BIN} daemon >> {DAEMON_LOG} 2>&1"


def cargo_path():
    found = shutil.which("cargo")
    if found:
        return found
    for candidate in (os.path.expanduser("~/.cargo/bin/cargo"), "/usr/local/cargo/bin/cargo"):
        if os.path.isfile(candidate):
            return candidate
    return None


RUSTUP_URL = "https://sh.rustup.rs"
CARGO_BIN_DIR = os.path.expanduser("~/.cargo/bin")


def _run(cmd, timeout=600, env=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except FileNotFoundError:
        return 127, f"not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, "timed out"


def _cargo_env():
    """~/.cargo/bin is not on PATH for a cron/bot process, and cron's PATH is
    minimal, so give the build the standard system dirs too."""
    env = dict(os.environ)
    parts = [CARGO_BIN_DIR] + env.get("PATH", "").split(":")
    for d in ("/usr/local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"):
        if d not in parts:
            parts.append(d)
    env["PATH"] = ":".join(p for p in parts if p)
    return env


LINKERS = ("gcc", "cc", "clang", "aarch64-linux-gnu-gcc", "arm-linux-gnueabihf-gcc")


def find_compiler(details=None):
    """Return a linker that ACTUALLY runs.

    which() and os.access() can both say no when the file is fine, and say yes
    when it is not (a dangling alternative, a noexec mount, a wrong mode), so
    every candidate is executed for real and the first one that runs wins."""
    seen = set()
    for name in LINKERS:
        for path in (shutil.which(name), f"/usr/bin/{name}", f"/bin/{name}", f"/usr/local/bin/{name}"):
            if not path or path in seen:
                continue
            seen.add(path)
            try:
                r = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=20)
            except FileNotFoundError:
                note = "missing"
            except PermissionError:
                note = "PERMISSION DENIED (not executable, or on a noexec mount)"
            except Exception as e:
                note = str(e)
            else:
                if r.returncode == 0:
                    return path
                note = f"exited {r.returncode}"
            if details is not None:
                details.append(f"{path}: {note}")
    return None


def file_facts(paths):
    """Modes/owners, so a broken linker is visible instead of guessed at."""
    lines = []
    for path in paths:
        code, out = _run(["stat", "-c", "%A %U:%G %n", path], timeout=10)
        lines.append(out.strip() if code == 0 else f"{path}: absent")
    return lines


def install_rust():
    """One-time toolchain install into ~/.cargo -- no sudo, no shell profiles."""
    if not shutil.which("curl"):
        print("curl is missing. Install it once:  sudo apt install -y curl")
        return False
    print("Rust toolchain not found -- installing it now (one time, no sudo,")
    print("minimal profile; a few minutes on a Pi)...")
    os.makedirs(SHM, exist_ok=True)
    installer = f"{SHM}/rustup-init.sh"  # RAM, not the SD card
    code, out = _run(["curl", "--proto", "=https", "--tlsv1.2", "-sSf",
                      "-o", installer, RUSTUP_URL], timeout=180)
    if code != 0:
        print("Could not download the Rust installer:\n" + out.strip()[-800:])
        return False
    code, out = _run(["sh", installer, "-y", "--profile", "minimal", "--no-modify-path"], timeout=1500)
    try:
        os.remove(installer)
    except OSError:
        pass
    if code != 0:
        print("Rust installer FAILED:\n" + out.strip()[-1200:])
        return False
    if not cargo_path():
        print("Installer finished but cargo is still missing under ~/.cargo/bin.")
        return False
    print("Rust toolchain installed.")
    return True


def binary_version():
    if not os.path.isfile(BIN):
        return None
    code, out = _run([BIN, "version"], timeout=10)
    return out.strip() if code == 0 else "installed but not runnable"


def read_crontab():
    code, out = _run(["crontab", "-l"], timeout=15)
    if code != 0:
        return ""
    return out


def write_crontab(text):
    try:
        r = subprocess.run(["crontab", "-"], input=text, text=True, capture_output=True, timeout=15)
    except Exception as e:
        return False, str(e)
    if r.returncode != 0:
        return False, (r.stderr or "").strip() or "crontab rejected the file"
    return True, ""


def crontab_owners():
    """Which of the daemon's jobs are still started from cron."""
    active = []
    for line in read_crontab().splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if any(job in stripped for job in DAEMON_JOBS):
            active.append(stripped)
    return active


def daemon_heartbeat():
    if not os.path.isfile(HEARTBEAT):
        return None, []
    age = int(time.time() - os.path.getmtime(HEARTBEAT))
    try:
        with open(HEARTBEAT) as f:
            return age, f.read().strip().splitlines()
    except OSError:
        return age, []


def status():
    cargo = cargo_path()
    rustc = shutil.which("rustc") or (os.path.expanduser("~/.cargo/bin/rustc")
                                     if os.path.isfile(os.path.expanduser("~/.cargo/bin/rustc")) else None)
    print("Rust core (homelab-core)")
    print(f"  source   : {RUST} {'ok' if os.path.isdir(RUST) else 'MISSING -- /sync first'}")
    print(f"  cargo    : {cargo or 'not installed'}")
    print(f"  rustc    : {rustc or 'not installed'}")
    details = []
    linker = find_compiler(details)
    print(f"  linker   : {linker or 'no working C linker'}")
    version = binary_version()
    print(f"  binary   : {BIN} {'-- ' + version if version else '(not built yet)'}")

    age, beat = daemon_heartbeat()
    if age is None:
        print("  daemon   : not running")
    else:
        state = "running" if age < 45 else "STALE heartbeat"
        print(f"  daemon   : {state} (heartbeat {age}s old)")
        for line in beat:
            print(f"             {line}")

    owners = crontab_owners()
    if owners:
        print(f"  cron     : {len(owners)} of the daemon's jobs still start from cron")
    else:
        print("  cron     : the daemon's jobs are not in cron (daemon owns them)")

    count = 0
    if os.path.isdir(SCRIPTS):
        count = len([f for f in os.listdir(SCRIPTS) if f.endswith(".py")])
    print(f"  delegated: {count} python scripts reachable via 'homelab-core run <script>'")
    if not cargo:
        print("\nRust is not installed yet. /core build installs it once by itself, then builds.")
    elif not linker:
        print("\nNo linker runs from this process. Candidates:")
        for line in details:
            print("  " + line)
        for line in file_facts(["/usr/bin/cc", "/usr/bin/gcc"]):
            print("  " + line)
        code_m, mounts = _run(["findmnt", "-no", "OPTIONS", "/"], timeout=10)
        if code_m == 0:
            print(f"  / mount options: {mounts.strip()}")
        print("Fix once on the Pi:  sudo apt install --reinstall -y gcc")
        print("Or just /core build -- it falls back to a static build that needs no gcc.")


def _install_binary(built):
    os.makedirs(BIN_DIR, exist_ok=True)
    shutil.copy2(built, BIN)
    os.chmod(BIN, 0o755)
    size = os.path.getsize(BIN) // 1024
    print(f"Installed {BIN} ({size} KB)")
    print(binary_version() or "binary installed but would not run")
    return 0


def _build_selfcontained(cargo, env):
    """When no C compiler can be executed, link with rustup's own rust-lld and
    the bundled musl startup objects: a fully static binary, no gcc involved."""
    rustup = os.path.expanduser("~/.cargo/bin/rustup")
    if not os.path.isfile(rustup):
        rustup = shutil.which("rustup")
    if not rustup or not os.path.isfile(rustup):
        print("rustup is missing, so the self-contained build is not available.")
        return None
    print("Building a self-contained binary instead (rustup's bundled linker,")
    print("static, no system gcc involved)...")
    code, out = _run([rustup, "target", "add", "aarch64-unknown-linux-musl"], timeout=900, env=env)
    if code != 0:
        print("Could not add the self-contained target:\n" + out.strip()[-600:])
        return None
    env.pop("RUSTFLAGS", None)
    code, out = _run([cargo, "build", "--release", "--target", "aarch64-unknown-linux-musl",
                      "--manifest-path", f"{RUST}/Cargo.toml"], timeout=1800, env=env)
    if code != 0:
        print("Self-contained build FAILED:\n" + out.strip()[-900:])
        return None
    built = f"{RUST}/target/aarch64-unknown-linux-musl/release/homelab-core"
    return built if os.path.isfile(built) else None


def build():
    if not os.path.isdir(RUST):
        print(f"Rust source missing at {RUST} -- run /sync first.")
        return 1
    cargo = cargo_path()
    if not cargo:
        if not install_rust():
            return 1
        cargo = cargo_path()
        if not cargo:
            return 1

    details = []
    linker = find_compiler(details)
    env = _cargo_env()
    built = None
    if linker:
        env["RUSTFLAGS"] = (env.get("RUSTFLAGS", "") + f" -C linker={linker}").strip()
        print(f"Linker: {linker}")
        print("Building homelab-core (no crates, so this is quick)...")
        code, out = _run([cargo, "build", "--release", "--manifest-path", f"{RUST}/Cargo.toml"],
                         timeout=1800, env=env)
        candidate = f"{RUST}/target/release/homelab-core"
        if code == 0 and os.path.isfile(candidate):
            built = candidate
        else:
            print("Build with the system compiler FAILED:\n" + out.strip()[-900:])
    else:
        print("No C compiler can be run from this process. Candidates:")
        for line in details:
            print("  " + line)
        for line in file_facts(["/usr/bin/cc", "/usr/bin/gcc"]):
            print("  " + line)

    if not built:
        built = _build_selfcontained(cargo, env)
    if not built:
        print("\nCould not produce a binary. Reinstalling the compiler once may fix it:")
        print("  sudo apt install --reinstall -y gcc")
        return 1

    return _install_binary(built)


def start_daemon():
    os.makedirs(SHM, exist_ok=True)
    out = open(DAEMON_LOG, "a")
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
    age, _ = daemon_heartbeat()
    if age is None:
        print(f"Daemon did not start -- see {DAEMON_LOG}")
        return False
    print(f"Daemon running (heartbeat {age}s old)")
    return True


def stop_daemon():
    pid = None
    try:
        with open(LOCK) as f:
            pid = int(f.read().strip())
    except (OSError, ValueError):
        pid = None
    if pid:
        try:
            os.kill(pid, signal.SIGTERM)
            time.sleep(1)
            print(f"Stopped the daemon (pid {pid}).")
        except ProcessLookupError:
            print("The daemon was not running.")
        except PermissionError as e:
            print(f"Could not stop the daemon (pid {pid}): {e}")
    try:
        os.remove(LOCK)
    except OSError:
        pass


def install_daemon():
    if not os.path.isfile(BIN):
        code = build()
        if code != 0:
            return code

    current = read_crontab()
    if current is None:
        print("Could not read the crontab.")
        return 1
    try:
        with open(CRONTAB_BAK, "w") as f:
            f.write(current)
    except OSError as e:
        print(f"Could not back up the crontab: {e}")
        return 1

    lines = []
    moved = 0
    for line in current.splitlines():
        stripped = line.strip()
        if stripped.startswith("@reboot") and "homelab-core" in stripped:
            continue
        if stripped.startswith(DAEMON_MARK.strip()):
            lines.append(line)
            continue
        if not stripped.startswith("#") and any(job in stripped for job in DAEMON_JOBS):
            lines.append(DAEMON_MARK + line)
            moved += 1
            continue
        lines.append(line)

    while lines and not lines[-1].strip():
        lines.pop()
    lines.append(DAEMON_LINE)

    ok, err = write_crontab("\n".join(lines) + "\n")
    if not ok:
        print(f"Crontab not applied: {err}")
        return 1

    print(f"Moved {moved} cron job(s) into the daemon (backup: {CRONTAB_BAK}).")
    print(f"Daemon starts on boot: {DAEMON_LINE}")
    start_daemon()
    print("\nNote: /sync re-applies the repo crontab. If it puts those lines back,")
    print("run /core install again -- it is idempotent.")
    return 0


def uninstall_daemon():
    stop_daemon()
    current = read_crontab()
    lines = []
    for line in current.splitlines():
        stripped = line.strip()
        if stripped.startswith("@reboot") and "homelab-core" in stripped:
            continue
        if stripped.startswith(DAEMON_MARK.strip()):
            lines.append(line[len(DAEMON_MARK):])
            continue
        lines.append(line)

    ok, err = write_crontab("\n".join(lines) + "\n")
    if not ok:
        print(f"Crontab not applied: {err}")
        return 1
    print("Cron owns the periodic jobs again (the daemon is stopped).")
    return 0


def main():
    args = sys.argv[1:]
    if "--install-daemon" in args:
        sys.exit(install_daemon())
    if "--uninstall-daemon" in args:
        sys.exit(uninstall_daemon())
    if "--build" in args:
        sys.exit(build())
    status()


if __name__ == "__main__":
    main()