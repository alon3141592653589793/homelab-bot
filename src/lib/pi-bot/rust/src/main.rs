//! homelab-core — the Pi bot's core.
//!
//! One binary, one command registry. Every command is a row in COMMANDS below,
//! so adding or changing one is a single line plus its function — that is what
//! keeps future edits small. Anything not ported yet still runs through `run`,
//! which execs the matching Python script, so the bot never has a broken
//! window while commands move over.

mod daemon;
mod delegate;
mod status;

use std::env;
use std::process;

const VERSION: &str = env!("CARGO_PKG_VERSION");

/// name, one-line description, handler. Adding a command = one row here.
const COMMANDS: &[(&str, &str, fn(&[String]) -> i32)] = &[
    (
        "status",
        "system metrics, read straight from /proc and /sys",
        status::cmd,
    ),
    (
        "daemon",
        "run the periodic jobs in-process (replaces their cron lines)",
        daemon::cmd,
    ),
    (
        "run",
        "run a Python script from scripts/ (bridge)",
        delegate::cmd,
    ),
    (
        "scripts",
        "list the Python scripts 'run' can reach",
        delegate::scripts_cmd,
    ),
];

fn help() {
    println!("homelab-core — the Pi bot's core (Rust, std only)\n");
    println!("USAGE");
    let width = COMMANDS
        .iter()
        .map(|(name, _, _)| name.len())
        .max()
        .unwrap_or(4)
        .max("version".len());
    for (name, desc, _) in COMMANDS {
        println!("  {:<width$}  {}", name, desc, width = width);
    }
    println!("  {:<width$}  print the version", "version", width = width);
    println!("  {:<width$}  this text", "help", width = width);
    println!();
    println!("Everything not ported yet is still a Python script and runs through 'run',");
    println!("so the core can be adopted one command at a time without breaking the bot.");
    println!("Set HOMELAB_SCRIPTS to override where scripts/ is found.");
}

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    let cmd = args.get(0).map(String::as_str).unwrap_or("help");
    let rest: &[String] = if args.len() > 1 { &args[1..] } else { &[] };

    let code = match cmd {
        "help" | "-h" | "--help" => {
            help();
            0
        }
        "version" | "-V" | "--version" => {
            println!("homelab-core {}", VERSION);
            0
        }
        other => match COMMANDS.iter().find(|(name, _, _)| *name == other) {
            Some((_, _, handler)) => handler(rest),
            None => {
                eprintln!("unknown command: {}\n", other);
                help();
                2
            }
        },
    };

    if code != 0 {
        process::exit(code);
    }
}