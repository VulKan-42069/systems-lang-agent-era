use std::hint::black_box;
use std::time::Instant;

#[inline(always)]
fn next_lcg(s: &mut u64) -> u64 {
    *s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
    *s
}

fn run_kernel(src: &[u8], comp: &mut Vec<u8>, dec: &mut Vec<u8>) -> u64 {
    comp.clear();
    dec.clear();
    let n = src.len();
    let mut i = 0usize;
    while i < n {
        let mut run = 1usize;
        while i + run < n && src[i + run] == src[i] && run < 130 { run += 1; }
        if run >= 3 {
            comp.push((128 + (run - 3)) as u8);
            comp.push(src[i]);
            i += run;
        } else {
            let lit_start = i;
            let mut lit_len = 0usize;
            while i < n && lit_len < 128 {
                if i + 2 < n && src[i] == src[i + 1] && src[i] == src[i + 2] { break; }
                i += 1;
                lit_len += 1;
            }
            comp.push((lit_len - 1) as u8);
            comp.extend_from_slice(&src[lit_start..lit_start + lit_len]);
        }
    }
    let mut p = 0usize;
    let cn = comp.len();
    while p < cn {
        let hdr = comp[p];
        p += 1;
        if hdr >= 128 {
            let run = (hdr - 128) as usize + 3;
            let val = comp[p];
            p += 1;
            for _ in 0..run { dec.push(val); }
        } else {
            let lit = hdr as usize + 1;
            dec.extend_from_slice(&comp[p..p + lit]);
            p += lit;
        }
    }
    if dec.len() != n { return 0; }
    let mut fnv: u64 = 14695981039346656037;
    for &b in dec.iter() {
        fnv ^= b as u64;
        fnv = fnv.wrapping_mul(1099511628211);
    }
    (fnv ^ (cn as u64)) & 0x7FFFFFFFFFFFFFFF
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
    let n = 8 * 1024 * 1024usize;
    let mut src = Vec::with_capacity(n);
    let mut s = 777777777u64;
    while src.len() < n {
        let r = next_lcg(&mut s) >> 32;
        let mode = r & 3;
        let mut len = ((r >> 2) % 48) as usize + 1;
        if src.len() + len > n { len = n - src.len(); }
        if mode < 2 {
            let v = ((r >> 10) & 0xFF) as u8;
            for _ in 0..len { src.push(v); }
        } else {
            for _ in 0..len { src.push(((next_lcg(&mut s) >> 32) & 0xFF) as u8); }
        }
    }
    let mut comp = Vec::with_capacity(n);
    let mut dec = Vec::with_capacity(n);

    for _ in 0..warmup { black_box(run_kernel(&src, &mut comp, &mut dec)); }
    let mut times = Vec::with_capacity(iters);
    let mut checksum = 0u64;
    for _ in 0..iters {
        let t0 = Instant::now();
        checksum = black_box(run_kernel(&src, &mut comp, &mut dec));
        times.push(t0.elapsed().as_secs_f64() * 1000.0);
    }
    print!("{{\"kernel\":\"k6_rle_lz\",\"lang\":\"rust\",\"checksum\":{},\"warmup\":{},\"iters\":{},\"times_ms\":[", checksum, warmup, iters);
    for (idx, t) in times.iter().enumerate() {
        if idx > 0 { print!(","); }
        print!("{:.6}", t);
    }
    println!("]}}");
}
