use std::hint::black_box;
use std::time::Instant;

#[inline(always)]
fn next_lcg(s: &mut u64) -> u64 {
    *s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
    *s
}

fn run_kernel(
    row_ptr: &[u32],
    col_idx: &[u32],
    dist: &mut [i32],
    queue: &mut [u32],
    v_cnt: usize,
    runs: usize,
) -> u64 {
    let mut acc = 0u64;
    for r in 0..runs {
        dist.fill(-1);
        let root = ((r as u64 * 104729 + 17) % v_cnt as u64) as usize;
        let (mut head, mut tail) = (0usize, 0usize);
        dist[root] = 0;
        queue[tail] = root as u32;
        tail += 1;
        while head < tail {
            let u = queue[head] as usize;
            head += 1;
            let nd = dist[u] + 1;
            let e0 = row_ptr[u] as usize;
            let e1 = row_ptr[u + 1] as usize;
            for e in e0..e1 {
                let v = col_idx[e] as usize;
                if dist[v] < 0 {
                    dist[v] = nd;
                    queue[tail] = v as u32;
                    tail += 1;
                }
            }
        }
        let mut run_sum = 0u64;
        for u in 0..v_cnt {
            if dist[u] >= 0 {
                run_sum += (dist[u] as u64 + 1) * (u as u64 + 1);
            }
        }
        acc = acc.wrapping_mul(31).wrapping_add(run_sum) & 0x7FFFFFFFFFFFFFFF;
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
    let v_cnt = 150_000usize;
    let deg = 8usize;
    let mut row_ptr = vec![0u32; v_cnt + 1];
    let mut col_idx = vec![0u32; v_cnt * deg];
    let mut s = 246813579u64;
    for u in 0..v_cnt {
        row_ptr[u] = (u * deg) as u32;
        for k in 0..deg {
            let v = ((next_lcg(&mut s) >> 32) % v_cnt as u64) as u32;
            col_idx[u * deg + k] = v;
        }
    }
    row_ptr[v_cnt] = (v_cnt * deg) as u32;
    let mut dist = vec![-1i32; v_cnt];
    let mut queue = vec![0u32; v_cnt];

    for _ in 0..warmup { black_box(run_kernel(&row_ptr, &col_idx, &mut dist, &mut queue, v_cnt, 12)); }
    let mut times = Vec::with_capacity(iters);
    let mut checksum = 0u64;
    for _ in 0..iters {
        let t0 = Instant::now();
        checksum = black_box(run_kernel(&row_ptr, &col_idx, &mut dist, &mut queue, v_cnt, 12));
        times.push(t0.elapsed().as_secs_f64() * 1000.0);
    }
    print!("{{\"kernel\":\"k5_graph_bfs\",\"lang\":\"rust\",\"checksum\":{},\"warmup\":{},\"iters\":{},\"times_ms\":[", checksum, warmup, iters);
    for (idx, t) in times.iter().enumerate() {
        if idx > 0 { print!(","); }
        print!("{:.6}", t);
    }
    println!("]}}");
}
