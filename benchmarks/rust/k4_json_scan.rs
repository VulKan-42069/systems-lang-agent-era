use std::fmt::Write as FmtWrite;
use std::hint::black_box;
use std::time::Instant;

#[inline(always)]
fn next_lcg(s: &mut u64) -> u64 {
    *s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
    *s
}

#[inline(always)]
fn parse_u64_at(data: &[u8], pos: &mut usize, end: usize) -> u64 {
    let mut v = 0u64;
    while *pos < end {
        let c = data[*pos];
        if c >= b'0' && c <= b'9' {
            v = v * 10 + (c - b'0') as u64;
            *pos += 1;
        } else {
            break;
        }
    }
    v
}

fn run_kernel(data: &[u8]) -> u64 {
    let mut reg_sum = [0u64; 4];
    let mut ok_cnt = 0u64;
    let n = data.len();
    let mut i = 0usize;
    while i < n {
        let mut line_end = i;
        while line_end < n && data[line_end] != b'\n' { line_end += 1; }
        let mut p = i;
        let (mut id, mut val, mut ok) = (0u64, 0u64, 0u64);
        let mut reg = 0usize;
        while p < line_end {
            if data[p] == b'"' {
                p += 1;
                let ks = p;
                while p < line_end && data[p] != b'"' { p += 1; }
                let kl = p - ks;
                if p < line_end { p += 1; }
                if p < line_end && data[p] == b':' { p += 1; }
                if kl == 2 && data[ks] == b'i' && data[ks + 1] == b'd' {
                    id = parse_u64_at(data, &mut p, line_end);
                } else if kl == 6 && data[ks] == b'r' {
                    if p < line_end && data[p] == b'"' { p += 1; }
                    if p + 1 < line_end {
                        let (c0, c1) = (data[p], data[p + 1]);
                        reg = if c0 == b'M' && c1 == b'Y' { 0 }
                              else if c0 == b'J' && c1 == b'P' { 1 }
                              else if c0 == b'U' && c1 == b'S' { 2 }
                              else { 3 };
                    }
                    while p < line_end && data[p] != b'"' { p += 1; }
                    if p < line_end { p += 1; }
                } else if kl == 3 && data[ks] == b'v' {
                    val = parse_u64_at(data, &mut p, line_end);
                } else if kl == 2 && data[ks] == b'o' && data[ks + 1] == b'k' {
                    ok = parse_u64_at(data, &mut p, line_end);
                }
            } else {
                p += 1;
            }
        }
        if ok == 1 {
            reg_sum[reg] += val + (id & 255);
            ok_cnt += 1;
        }
        i = line_end + 1;
    }
    let mut acc = ok_cnt;
    for r in 0..4 {
        acc = acc.wrapping_mul(1315423911).wrapping_add(reg_sum[r]) & 0x7FFFFFFFFFFFFFFF;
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
    let lines = 150_000usize;
    let regs = ["MY", "JP", "US", "DE"];
    let mut text = String::with_capacity(lines * 48);
    let mut s = 135792468u64;
    for k in 0..lines {
        let r1 = next_lcg(&mut s);
        let r2 = next_lcg(&mut s);
        let reg = ((r1 >> 32) & 3) as usize;
        let val = (r2 >> 32) % 100000;
        let ok = (r1 >> 40) & 1;
        let _ = writeln!(text, "{{\"id\":{},\"region\":\"{}\",\"val\":{},\"ok\":{}}}", k, regs[reg], val, ok);
    }
    let data = text.into_bytes();

    for _ in 0..warmup { black_box(run_kernel(&data)); }
    let mut times = Vec::with_capacity(iters);
    let mut checksum = 0u64;
    for _ in 0..iters {
        let t0 = Instant::now();
        checksum = black_box(run_kernel(&data));
        times.push(t0.elapsed().as_secs_f64() * 1000.0);
    }
    print!("{{\"kernel\":\"k4_json_scan\",\"lang\":\"rust\",\"checksum\":{},\"warmup\":{},\"iters\":{},\"times_ms\":[", checksum, warmup, iters);
    for (idx, t) in times.iter().enumerate() {
        if idx > 0 { print!(","); }
        print!("{:.6}", t);
    }
    println!("]}}");
}
