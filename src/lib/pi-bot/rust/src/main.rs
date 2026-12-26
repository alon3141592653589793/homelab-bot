//! homelab-core — the Pi bot's core.
//!
//! Small on purpose: the commands that are hot or reliability-critical run
//! natively here (no Python interpreter start-up, no psutil), and everything
//! not ported yet runs through `run`, which execs the matching Python script.
//! That bridge is what makes the migration incremental: the bot keeps working
//! while commands move over one at a time.

mod delegate;
mod status;

use std::env;
use std::process;

const VERSION: &str = env!("CARGO_PKG_VERSION");

const HELP: &str = "\
homelab-core — the Pi bot's core (Rust, std only)

USAGE
  homelab-core status             system metrics, read straight from /proc and /sys
  homelab-core run <script> [a]   run a Python script from scripts/ (bridge)
  homelab-core scripts            list the scripts 'run' can reach
  homelab-core version            print the version
  homelab-core help               this text

Everything not ported yet is still a Python script and runs through 'run',
so the core can be adopted one command at a time without breaking the bot.
Set HOMELAB_SCRIPTS to override where scripts/ is found.";

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    let cmd = args.get(0).map(String::as_str).unwrap_or("help");
    let rest: &[String] = if args.len() > 1 { &args[1..] } else { &[] };

    let code = match cmd {
        "status" => {
            status::print();
            0
        }
        "run" => delegate::run(rest),
        "scripts" => {
            delegate::list();
            0
        }
        "version" | "-V" | "--version" => {
            println!("homelab-core {}", VERSION);
            0
        }
        "help" | "-h" | "--help" => {
            println!("{}", HELP);
            0
        }
        other => {
            eprintln!("unknown command: {}\n", other);
            println!("{}", HELP);
            2
        }
    };

    if code != 0 {
        process::exit(code);
    }
}