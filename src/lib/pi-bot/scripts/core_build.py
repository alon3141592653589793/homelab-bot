#!/usr/bin/env python3
"""Build / install the Rust core (homelab-core) on the Pi.

The Rust source lives in the repo at src/lib/pi-bot/rust/ (pulled by /sync).
This compiles it and installs the binary to ~/secure-pi-bot/bin/homelab-core.
No crates are used, so the build needs no network and takes seconds on a Pi.

  python3 core_build.py --status   # is it installed, which version
  python3 core_build.py --build    # cargo build --release + install

Discord: /core  and  /core build
"""
import os
import shutil
import subprocess
import sys

BOT = "/home/alon/secure-pi-bot"
RUST = f"{BOT}/src/lib/pi-bot/rust"
BIN_DIR = f"{BOT}/bin"
BIN = f"{BIN_DIR}/homelab-core"
SCRIPTS = f"{BOT}/scripts"


def cargo_path():
    found = shutil.which("cargo")
    if found:
        return found
    for candidate in (os.path.expanduser("~/.cargo/bin/cargo"), "/usr/local/cargo/bin/cargo"):
        if os.path.isfile(candidate):
            return candidate
    return None


def _run(cmd, timeout=600):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except FileNotFoundError:
        return 127, f"not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, "timed out"


def binary_version():
    if not os.path.isfile(BIN):
        return None
    code, out = _run([BIN, "version"], timeout=10)
    return out.strip() if code == 0 else "installed but not runnable"


def status():
    cargo = cargo_path()
    rustc = shutil.which("rustc") or (os.path.expanduser("~/.cargo/bin/rustc")
                                     if os.path.isfile(os.path.expanduser("~/.cargo/bin/rustc")) else None)
    print("Rust core (homelab-core)")
    print(f"  source   : {RUST} {'ok' if os.path.isdir(RUST) else 'MISSING -- /sync first'}")
    print(f"  cargo    : {cargo or 'not installed'}")
    print(f"  rustc    : {rustc or 'not installed'}")
    version = binary_version()
    print(f"  binary   : {BIN} {'-- ' + version if version else '(not built yet)'}")
    count = 0
    if os.path.isdir(SCRIPTS):
        count = len([f for f in os.listdir(SCRIPTS) if f.endswith(".py")])
    print(f"  delegated: {count} python scripts reachable via 'homelab-core run <script>'")
    if not cargo:
        print("\nTo build: install Rust once with")
        print("  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal")
        print("then /core build")


def build():
    if not os.path.isdir(RUST):
        print(f"Rust source missing at {RUST} -- run /sync first.")
        return 1
    cargo = cargo_path()
    if not cargo:
        print("cargo not installed. One-time, on the Pi:")
        print("  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal")
        print("  source $HOME/.cargo/env")
        print("then /core build")
        return 1

    print("Building homelab-core (no crates, so this is quick)...")
    code, out = _run([cargo, "build", "--release", "--manifest-path", f"{RUST}/Cargo.toml"], timeout=1800)
    if code != 0:
        print("Build FAILED:\n" + out.strip()[-1500:])
        return code

    built = f"{RUST}/target/release/homelab-core"
    if not os.path.isfile(built):
        print("Build reported success but the binary is missing.")
        return 1

    os.makedirs(BIN_DIR, exist_ok=True)
    shutil.copy2(built, BIN)
    os.chmod(BIN, 0o755)
    size = os.path.getsize(BIN) // 1024
    print(f"Installed {BIN} ({size} KB)")
    print(binary_version() or "binary installed but would not run")
    return 0


def main():
    if "--build" in sys.argv[1:]:
        sys.exit(build())
    status()


if __name__ == "__main__":
    main()