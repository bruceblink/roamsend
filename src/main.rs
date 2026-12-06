#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::time::Instant;

fn main() {
    if let Err(error) = alter_sendmer::run(Instant::now()) {
        eprintln!("RoamSend failed to start: {error}");
        std::process::exit(1);
    }
}
