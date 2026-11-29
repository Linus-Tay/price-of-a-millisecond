//! Command-line wrapper: `poam-race <opportunities stem> <delays.bin> <out.bin> [reps]`.
//! Checks the input hash, runs the hot loop `reps` times, writes the profits once and
//! prints timings as JSON. Only this file reads the clock.

use poam_race::{decode, profit_curve};
use sha2::{Digest, Sha256};
use std::{env, fs, process, time::Instant};

fn read_i64s(path: &str) -> Vec<i64> {
    let body = fs::read(path).unwrap_or_else(|e| fail(&format!("{path}: {e}")));
    body.chunks_exact(8).map(|c| i64::from_le_bytes(c.try_into().unwrap())).collect()
}

fn fail(msg: &str) -> ! {
    eprintln!("poam-race: {msg}");
    process::exit(1)
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 4 {
        fail("usage: poam-race <opportunities stem> <delays.bin> <out.bin> [reps]");
    }
    let (stem, delays_path, out_path) = (&args[1], &args[2], &args[3]);
    let reps: usize = args.get(4).map_or(1, |r| r.parse().unwrap_or_else(|_| fail("reps must be a number")));

    let body = fs::read(format!("{stem}.bin")).unwrap_or_else(|e| fail(&format!("{stem}.bin: {e}")));
    let meta = fs::read_to_string(format!("{stem}.json")).unwrap_or_else(|e| fail(&format!("{stem}.json: {e}")));
    let digest: String = Sha256::digest(&body).iter().map(|b| format!("{b:02x}")).collect();
    if !meta.contains(&format!("\"sha256\": \"{digest}\"")) {
        fail("opportunity file does not match its recorded hash; regenerate it");
    }
    let opps = decode(&body).unwrap_or_else(|e| fail(&e));
    let delays = read_i64s(delays_path);

    let mut timings_ns = Vec::with_capacity(reps);
    let mut profits = Vec::new();
    for _ in 0..reps.max(1) {
        let start = Instant::now();
        profits = std::hint::black_box(profit_curve(std::hint::black_box(&opps), &delays));
        timings_ns.push(start.elapsed().as_nanos());
    }
    let out: Vec<u8> = profits.iter().flat_map(|p| p.to_le_bytes()).collect();
    fs::write(out_path, &out).unwrap_or_else(|e| fail(&format!("{out_path}: {e}")));
    let out_hash: String = Sha256::digest(&out).iter().map(|b| format!("{b:02x}")).collect();
    let timings: Vec<String> = timings_ns.iter().map(u128::to_string).collect();
    println!(
        "{{\"races\": {}, \"delays\": {}, \"output_sha256\": \"{}\", \"timings_ns\": [{}]}}",
        opps.len(),
        delays.len(),
        out_hash,
        timings.join(", ")
    );
}
