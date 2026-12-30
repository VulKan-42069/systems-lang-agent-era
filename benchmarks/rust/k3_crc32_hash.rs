use std::hint::black_box;
use std::time::Instant;

#[inline(always)]
fn next_lcg(s: &mut u64) -> u64 {
    *s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
    *s
}

fn run_kernel(buf: &[u8], table: &[u32; 256], passes: usize) -> u64 {
    let mut crc: u32 = 0xFFFFFFFF;
    let mut fnv: u64 = 14695981039346656037;
    for _ in 0..passes {
        for &b in buf {
            crc = (crc >> 8) ^ table[((crc ^ (b as u32)) & 0xFF) as usize];
            fnv ^= b as u64;
            fnv = fnv.wrapping_mul(1099511628211);
        }
    }
    crc ^= 0xFFFFFFFF;
    (fnv ^ ((crc as u64) << 16)) & 0x7FFFFFFFFFFFFFFF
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
    let mut table = [0u32; 256];
    for idx in 0..256u32 {
        let mut c = idx;
        for _ in 0..8 { c = if (c & 1) != 0 { 0xEDB88320 ^ (c >> 1) } else { c >> 1 }; }
        table[idx as usize] = c;
    }
    let n = 16 * 1024 * 1024usize;
    let mut buf = Vec::with_capacity(n);
    let mut s = 42424242u64;
    for _ in 0..n { buf.push(((next_lcg(&mut s) >> 32) & 0xFF) as u8); }

    for _ in 0..warmup { black_box(run_kernel(&buf, &table, 5)); }
    let mut times = Vec::with_capacity(iters);
    let mut checksum = 0u64;
    for _ in 0..iters {
        let t0 = Instant::now();
        checksum = black_box(run_kernel(&buf, &table, 5));
        times.push(t0.elapsed().as_secs_f64() * 1000.0);
    }
    print!("{{\"kernel\":\"k3_crc32_hash\",\"lang\":\"rust\",\"checksum\":{},\"warmup\":{},\"iters\":{},\"times_ms\":[", checksum, warmup, iters);
    for (idx, t) in times.iter().enumerate() {
        if idx > 0 { print!(","); }
        print!("{:.6}", t);
    }
    println!("]}}");
}
