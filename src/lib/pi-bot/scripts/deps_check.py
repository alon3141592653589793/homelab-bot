#!/usr/bin/env python3
"""Check that everything the bot needs is installed on the Pi.

Reads dependencies.txt (repo: src/lib/pi-bot/dependencies.txt) and verifies
every entry: apt packages via dpkg, binaries on PATH, python modules by
importing them. /sync runs this automatically.

  python3 scripts/deps_check.py

Exit code 0 = nothing missing. Never installs anything (the bot has no sudo).
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# /sync mirrors scripts/ into ~/secure-pi-bot but not this file, which stays in
# the repo checkout (src/lib/pi-bot/dependencies.txt), so both are checked.
DEPS_CANDIDATES = (
    os.path.join(os.path.dirname(HERE), "dependencies.txt"),
    os.path.join(os.path.dirname(HERE), "src", "lib", "pi-bot", "dependencies.txt"),
)
PIP = "pip3 install --user --break-system-packages"


def load():
    path = next((p for p in DEPS_CANDIDATES if os.path.isfile(p)), None)
    if not path:
        return None
    items = []
    try:
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = [p.strip() for p in line.split("\t")]
                if len(parts) < 2:
                    continue
                while len(parts) < 4:
                    parts.append("")
                items.append(tuple(parts[:4]))
    except OSError:
        return None
    return items


def apt_installed(pkg):
    r = subprocess.run(["dpkg-query", "-W", "-f=${Status}", pkg],
                       capture_output=True, text=True, timeout=20)
    return r.returncode == 0 and "installed" in r.stdout


def py_installed(mod):
    r = subprocess.run([sys.executable, "-c", "import " + mod],
                       capture_output=True, text=True, timeout=30)
    return r.returncode == 0


def is_present(kind, name):
    if kind == "apt":
        return apt_installed(name)
    if kind == "py":
        return py_installed(name)
    return shutil.which(name) is not None


def fix_hint(kind, name, install):
    if kind == "apt":
        return "sudo apt install -y " + (install or name)
    if kind == "py":
        return PIP + " " + (install or name)
    if install:
        return "sudo apt install -y " + install
    return "install " + name


def main():
    items = load()
    if items is None:
        print("dependencies.txt not found -- skipping the dependency check.")
        return 0

    missing = []
    for kind, name, install, why in items:
        if not is_present(kind, name):
            missing.append((kind, name, install, why))

    total = len(items)
    if not missing:
        print(f"Dependencies: all {total} present.")
        return 0

    print(f"Dependencies: {total - len(missing)}/{total} present, {len(missing)} MISSING")
    width = max(len(n) for _, n, _, _ in missing)
    why_width = max([len(w) for _, _, _, w in missing] + [0])
    for kind, name, install, why in missing:
        line = f"  MISSING {kind:3} {name.ljust(width)}"
        if why:
            line += "  " + why.ljust(why_width)
        print(line.rstrip() + " -> " + fix_hint(kind, name, install))
    print("Install the lines above once, then /core or /sync again.")
    return 1


if __name__ == "__main__":
    sys.exit(main())