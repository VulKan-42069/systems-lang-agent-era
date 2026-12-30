use std::hint::black_box;
use std::time::Instant;

#[inline(always)]
fn next_lcg(s: &mut u64) -> u64 {
    *s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
    *s
}

fn run_kernel(arr: &[u64], max_key: u64, queries: usize) -> u64 {
    let mut state: u64 = 0x9E3779B97F4A7C15;
    let mut acc: u64 = 0;
    let n = arr.len();
    for _ in 0..queries {
        let key = (next_lcg(&mut state) & 0x3FFFFFFFFFFFFFFF) % max_key;
        let mut lo = 0usize;
        let mut hi = n;
        while lo < hi {
            let mid = lo + ((hi - lo) >> 1);
            if arr[mid] < key {
                lo = mid + 1;
            } else {
                hi = mid;
            }
        }
        acc = acc.wrapping_mul(31).wrapping_add(lo as u64) & 0x7FFFFFFFFFFFFFFF;
    }
    acc
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let (mut warmup, mut iters) = (3usize, 15usize);
    let mut i = 1;
    while i + 1 < args.len() {
        if args[i] == "--warmup" { warmup = args[i + 1].parse().unwrap(); i += 2; }
        else if args[i] == "--iters" { iters = args[i + 1].parse().unwrap(); i += 2; }
        else { i += 1; }
    }
    let n = 2_000_000usize;
    let q = 5_000_000usize;
    let mut arr = Vec::with_capacity(n);
    let mut s = 123456789u64;
    let mut cur = 7u64;
    for _ in 0..n {
        cur += (next_lcg(&mut s) & 15) + 1;
        arr.push(cur);
    }
    let max_key = arr[n - 1] + 10;

    for _ in 0..warmup {
        black_box(run_kernel(&arr, max_key, q));
    }
    let mut times = Vec::with_capacity(iters);
    let mut checksum = 0u64;
    for _ in 0..iters {
        let t0 = Instant::now();
        checksum = black_box(run_kernel(&arr, max_key, q));
        times.push(t0.elapsed().as_secs_f64() * 1000.0);
    }
    print!("{{\"kernel\":\"k1_binary_search\",\"lang\":\"rust\",\"checksum\":{},\"warmup\":{},\"iters\":{},\"times_ms\":[", checksum, warmup, iters);
    for (idx, t) in times.iter().enumerate() {
        if idx > 0 { print!(","); }
        print!("{:.6}", t);
    }
    println!("]}}");
}
