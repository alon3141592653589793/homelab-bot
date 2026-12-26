//! The resident scheduler.
//!
//! One process owns the cheap periodic jobs instead of one cron line (and one
//! fresh interpreter start-up) per job. Each job is a row in JOBS below, so
//! moving a script in or out is a single line.
//!
//! It writes a heartbeat to /dev/shm so `/core` can tell whether it is alive,
//! and it refuses to start twice (stale locks are detected by pid).

use std::fs::{self, OpenOptions};
use std::io::Write;
use std::path::PathBuf;
use std::process::{Command, Stdio};
use std::thread::sleep;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use crate::delegate;

const HEARTBEAT: &str = "/dev/shm/pi-bot/core_daemon.heartbeat";
const LOCK: &str = "/dev/shm/pi-bot/core_daemon.lock";
const JOB_LOG: &str = "/dev/shm/pi-bot/core_daemon_jobs.log";
const JOB_LOG_MAX: u64 = 512 * 1024;
const BOT_DIR: &str = "/home/alon/secure-pi-bot";
const STALE_AFTER: u64 = 45;

struct Job {
    script: &'static str,
    args: &'static [&'static str],
    every: u64,
}

/// The frequent jobs cron used to start one process at a time.
/// Anything safety-critical (pikud alerts) or self-healing (the watchdogs)
/// deliberately stays in cron so a problem here can never silence it.
const JOBS: &[Job] = &[
    Job { script: "fan_logger.py", args: &[], every: 60 },
    Job { script: "led_schedule.py", args: &[], every: 60 },
    Job { script: "profile_scheduler.py", args: &[], every: 60 },
    Job { script: "ssh_logger.py", args: &[], every: 60 },
    Job { script: "shabbat.py", args: &["--notify"], every: 3600 },
    Job { script: "net_scan_auto.py", args: &[], every: 3600 },
];

fn epoch() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
}

fn log(line: &str) {
    if let Some(parent) = PathBuf::from(JOB_LOG).parent() {
        let _ = fs::create_dir_all(parent);
    }
    if let Ok(mut file) = OpenOptions::new().create(true).append(true).open(JOB_LOG) {
        let _ = writeln!(file, "[{}] {}", epoch(), line);
    }
}

fn rotate_log() {
    if let Ok(meta) = fs::metadata(JOB_LOG) {
        if meta.len() > JOB_LOG_MAX {
            let _ = fs::write(JOB_LOG, "");
        }
    }
}

fn beat(start_epoch: u64, elapsed: u64, runs: u64) {
    let _ = fs::create_dir_all("/dev/shm/pi-bot");
    let text = format!(
        "pid={}\nstarted_epoch={}\nuptime_secs={}\njobs_run={}\nepoch={}\n",
        std::process::id(),
        start_epoch,
        elapsed,
        runs,
        epoch()
    );
    let _ = fs::write(HEARTBEAT, text);
}

fn run_job(job: &Job) -> Option<i32> {
    let dir = match delegate::scripts_dir() {
        Some(dir) => dir,
        None => {
            log("scripts directory not found");
            return None;
        }
    };
    let path = dir.join(job.script);
    if !path.is_file() {
        log(&format!("missing script: {}", job.script));
        return None;
    }

    log(&format!("run {}", job.script));
    let mut cmd = Command::new("python3");
    cmd.arg("-u")
        .arg(&path)
        .args(job.args)
        .current_dir(BOT_DIR)
        .stdin(Stdio::null());

    match OpenOptions::new().create(true).append(true).open(JOB_LOG) {
        Ok(file) => {
            if let Ok(err) = file.try_clone() {
                cmd.stdout(Stdio::from(file));
                cmd.stderr(Stdio::from(err));
            }
        }
        Err(_) => {
            cmd.stdout(Stdio::null()).stderr(Stdio::null());
        }
    }

    match cmd.status() {
        Ok(status) => status.code(),
        Err(err) => {
            log(&format!("{}: {}", job.script, err));
            None
        }
    }
}

fn acquire_lock() -> Result<(), String> {
    if let Ok(text) = fs::read_to_string(LOCK) {
        if let Ok(pid) = text.trim().parse::<u32>() {
            if PathBuf::from(format!("/proc/{}", pid)).exists() {
                return Err(format!("already running (pid {})", pid));
            }
        }
    }
    fs::create_dir_all("/dev/shm/pi-bot").map_err(|e| format!("cannot create /dev/shm/pi-bot: {}", e))?;
    fs::write(LOCK, format!("{}\n", std::process::id()))
        .map_err(|e| format!("cannot write lock: {}", e))
}

fn print_status() -> i32 {
    let path = PathBuf::from(HEARTBEAT);
    let text = match fs::read_to_string(&path) {
        Ok(text) => text,
        Err(_) => {
            println!("daemon : not running (no heartbeat at {})", HEARTBEAT);
            return 1;
        }
    };
    let age = fs::metadata(&path)
        .and_then(|meta| meta.modified())
        .ok()
        .and_then(|time| SystemTime::now().duration_since(time).ok())
        .map(|delta| delta.as_secs())
        .unwrap_or(0);

    println!(
        "daemon : {} (heartbeat {}s old)",
        if age < STALE_AFTER { "running" } else { "STALE" },
        age
    );
    for line in text.lines() {
        println!("  {}", line);
    }
    println!("  jobs   : {}", JOBS.len());
    for job in JOBS {
        println!("    {:<22} every {}s", job.script, job.every);
    }
    if age >= STALE_AFTER {
        1
    } else {
        0
    }
}

fn run_once() -> i32 {
    let mut failed = 0;
    for job in JOBS {
        rotate_log();
        match run_job(job) {
            Some(0) => println!("{:<22} ok", job.script),
            Some(code) => {
                println!("{:<22} exit {}", job.script, code);
                failed += 1;
            }
            None => {
                println!("{:<22} failed", job.script);
                failed += 1;
            }
        }
    }
    if failed > 0 {
        1
    } else {
        0
    }
}

pub fn cmd(args: &[String]) -> i32 {
    if args.iter().any(|arg| arg == "--status") {
        return print_status();
    }
    if args.iter().any(|arg| arg == "--once") {
        return run_once();
    }
    if let Err(message) = acquire_lock() {
        eprintln!("homelab-core daemon: {}", message);
        return 1;
    }

    let start = Instant::now();
    let start_epoch = epoch();
    // Stagger the first runs so a boot is not hit by every job at once.
    let mut due: Vec<Instant> = (0..JOBS.len())
        .map(|index| start + Duration::from_secs(index as u64 * 5))
        .collect();
    let mut runs: u64 = 0;
    let mut last_beat = Instant::now();

    beat(start_epoch, 0, runs);
    log("daemon started");

    loop {
        let now = Instant::now();
        for (index, job) in JOBS.iter().enumerate() {
            if now >= due[index] {
                rotate_log();
                run_job(job);
                runs += 1;
                due[index] = Instant::now() + Duration::from_secs(job.every);
            }
        }
        if last_beat.elapsed() >= Duration::from_secs(15) {
            beat(start_epoch, start.elapsed().as_secs(), runs);
            last_beat = Instant::now();
        }
        sleep(Duration::from_secs(1));
    }
}