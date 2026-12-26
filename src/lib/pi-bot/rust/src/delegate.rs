//! The bridge to everything not ported yet: run a Python script from scripts/
//! exactly as the bot would, with the same stdout/stderr.

use std::env;
use std::fs;
use std::path::PathBuf;
use std::process::{Command, Stdio};

pub(crate) fn scripts_dir() -> Option<PathBuf> {
    if let Ok(custom) = env::var("HOMELAB_SCRIPTS") {
        let path = PathBuf::from(custom);
        if path.is_dir() {
            return Some(path);
        }
    }
    if let Ok(exe) = env::current_exe() {
        if let Some(dir) = exe.parent() {
            // bin/homelab-core -> ../scripts
            let sibling = dir.join("..").join("scripts");
            if sibling.is_dir() {
                if let Ok(clean) = sibling.canonicalize() {
                    return Some(clean);
                }
            }
        }
    }
    let fallback = PathBuf::from("/home/alon/secure-pi-bot/scripts");
    if fallback.is_dir() {
        Some(fallback)
    } else {
        None
    }
}

/// Registry entry point: `homelab-core run <script> [args...]`.
pub fn cmd(args: &[String]) -> i32 {
    run(args)
}

/// Registry entry point: `homelab-core scripts`.
pub fn scripts_cmd(_args: &[String]) -> i32 {
    list();
    0
}

pub fn run(args: &[String]) -> i32 {
    let (name, rest) = match args.split_first() {
        Some(pair) => (pair.0.as_str(), pair.1),
        None => {
            eprintln!("usage: homelab-core run <script> [args...]");
            return 2;
        }
    };
    if name.contains('/') || name.contains("..") {
        eprintln!("refusing a path-like script name: {}", name);
        return 2;
    }

    let dir = match scripts_dir() {
        Some(dir) => dir,
        None => {
            eprintln!("scripts directory not found (set HOMELAB_SCRIPTS)");
            return 2;
        }
    };

    let mut file = name.to_string();
    if !file.ends_with(".py") {
        file.push_str(".py");
    }
    let path = dir.join(&file);
    if !path.is_file() {
        eprintln!("no such script: {}", path.display());
        return 2;
    }

    match Command::new("python3")
        .arg("-u")
        .arg(&path)
        .args(rest)
        .stdin(Stdio::null())
        .status()
    {
        Ok(status) => status.code().unwrap_or(1),
        Err(err) => {
            eprintln!("could not start python3: {}", err);
            1
        }
    }
}

pub fn list() {
    let dir = match scripts_dir() {
        Some(dir) => dir,
        None => {
            eprintln!("scripts directory not found (set HOMELAB_SCRIPTS)");
            return;
        }
    };
    let entries = match fs::read_dir(&dir) {
        Ok(entries) => entries,
        Err(err) => {
            eprintln!("cannot read {}: {}", dir.display(), err);
            return;
        }
    };
    let mut names: Vec<String> = entries
        .filter_map(|entry| entry.ok())
        .map(|entry| entry.file_name().to_string_lossy().to_string())
        .filter(|name| name.ends_with(".py"))
        .collect();
    names.sort();
    for name in names {
        println!("{}", name);
    }
}