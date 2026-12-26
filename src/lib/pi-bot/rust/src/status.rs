//! Native system metrics. Reads /proc and /sys directly — no psutil, no
//! subprocesses, so this is a few milliseconds instead of a Python start-up.

use std::fs;
use std::net::UdpSocket;
use std::thread::sleep;
use std::time::Duration;

fn read(path: &str) -> Option<String> {
    fs::read_to_string(path).ok().map(|s| s.trim().to_string())
}

fn number<T: std::str::FromStr>(path: &str) -> Option<T> {
    read(path).and_then(|s| s.parse::<T>().ok())
}

/// (used MB, total MB)
fn memory() -> Option<(u64, u64)> {
    let text = fs::read_to_string("/proc/meminfo").ok()?;
    let mut total = 0u64;
    let mut available = 0u64;
    for line in text.lines() {
        let mut parts = line.split_whitespace();
        let key = match parts.next() {
            Some(k) => k,
            None => continue,
        };
        let value: u64 = match parts.next().and_then(|v| v.parse().ok()) {
            Some(v) => v,
            None => continue,
        };
        match key {
            "MemTotal:" => total = value,
            "MemAvailable:" => available = value,
            _ => {}
        }
    }
    if total == 0 {
        return None;
    }
    Some((total.saturating_sub(available) / 1024, total / 1024))
}

/// (busy, total) jiffies from the first /proc/stat line.
fn cpu_times() -> Option<(u64, u64)> {
    let text = read("/proc/stat")?;
    let line = text.lines().next()?;
    let mut parts = line.split_whitespace();
    if parts.next()? != "cpu" {
        return None;
    }
    let mut fields = Vec::new();
    for raw in parts {
        if let Ok(v) = raw.parse::<u64>() {
            fields.push(v);
        }
    }
    if fields.len() < 4 {
        return None;
    }
    let idle = fields[3] + fields.get(4).copied().unwrap_or(0);
    let total: u64 = fields.iter().take(8).sum();
    Some((total.saturating_sub(idle), total))
}

fn cpu_percent() -> Option<f64> {
    let (busy_a, total_a) = cpu_times()?;
    sleep(Duration::from_millis(120));
    let (busy_b, total_b) = cpu_times()?;
    let dt = total_b.saturating_sub(total_a);
    if dt == 0 {
        return None;
    }
    let db = busy_b.saturating_sub(busy_a);
    Some(db as f64 * 100.0 / dt as f64)
}

fn load_average() -> Option<String> {
    let text = read("/proc/loadavg")?;
    let mut parts = text.split_whitespace();
    let one = parts.next()?;
    let five = parts.next()?;
    let fifteen = parts.next()?;
    Some(format!("{} {} {}", one, five, fifteen))
}

fn uptime() -> Option<String> {
    let text = read("/proc/uptime")?;
    let first = text.split_whitespace().next()?;
    let secs = first.parse::<f64>().ok()? as u64;
    let days = secs / 86_400;
    let hours = (secs % 86_400) / 3_600;
    let minutes = (secs % 3_600) / 60;
    Some(if days > 0 {
        format!("{}d {:02}h {:02}m", days, hours, minutes)
    } else {
        format!("{}h {:02}m", hours, minutes)
    })
}

/// The LAN address: a UDP "connect" picks the outbound interface but sends
/// nothing.
fn local_ip() -> Option<String> {
    let socket = UdpSocket::bind("0.0.0.0:0").ok()?;
    socket.connect("8.8.8.8:80").ok()?;
    socket.local_addr().ok().map(|addr| addr.ip().to_string())
}

/// Registry entry point: `homelab-core status`.
pub fn cmd(_args: &[String]) -> i32 {
    print();
    0
}

pub fn print() {
    let mut rows: Vec<(&str, String)> = Vec::new();

    if let Some(host) = read("/etc/hostname") {
        rows.push(("Host", host));
    }
    if let Some(milli) = number::<f64>("/sys/class/thermal/thermal_zone0/temp") {
        rows.push(("Temp", format!("{:.1}C", milli / 1000.0)));
    }
    if let Some(percent) = cpu_percent() {
        rows.push(("CPU", format!("{:.0}%", percent)));
    }
    if let Some(khz) = number::<f64>("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq") {
        rows.push(("CPU freq", format!("{:.2} GHz", khz / 1_000_000.0)));
    }
    if let Some(load) = load_average() {
        rows.push(("Load", load));
    }
    if let Some((used, total)) = memory() {
        let percent = if total > 0 { used * 100 / total } else { 0 };
        rows.push(("RAM", format!("{} MB / {} MB ({}%)", used, total, percent)));
    }
    if let Some(up) = uptime() {
        rows.push(("Uptime", up));
    }
    if let Some(ip) = local_ip() {
        rows.push(("IP", ip));
    }

    if rows.is_empty() {
        println!("No metrics available (is this running on the Pi?)");
        return;
    }

    let width = rows.iter().map(|(label, _)| label.len()).max().unwrap_or(4);
    for (label, value) in rows {
        println!("{:<width$}  {}", label, value, width = width);
    }
}