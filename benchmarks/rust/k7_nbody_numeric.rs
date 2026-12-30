use std::hint::black_box;
use std::time::Instant;

#[inline(always)]
fn next_lcg(s: &mut u64) -> u64 {
    *s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
    *s
}

fn run_kernel(n: usize, steps: usize) -> u64 {
    let mut x = vec![0.0f64; n];
    let mut y = vec![0.0f64; n];
    let mut z = vec![0.0f64; n];
    let mut vx = vec![0.0f64; n];
    let mut vy = vec![0.0f64; n];
    let mut vz = vec![0.0f64; n];
    let mut m = vec![0.0f64; n];
    let mut s = 31415926535u64;
    for i in 0..n {
        x[i] = (next_lcg(&mut s) & 0xFFFFF) as f64 / 1048576.0 - 0.5;
        y[i] = (next_lcg(&mut s) & 0xFFFFF) as f64 / 1048576.0 - 0.5;
        z[i] = (next_lcg(&mut s) & 0xFFFFF) as f64 / 1048576.0 - 0.5;
        vx[i] = ((next_lcg(&mut s) & 0xFFFFF) as f64 / 1048576.0 - 0.5) * 0.1;
        vy[i] = ((next_lcg(&mut s) & 0xFFFFF) as f64 / 1048576.0 - 0.5) * 0.1;
        vz[i] = ((next_lcg(&mut s) & 0xFFFFF) as f64 / 1048576.0 - 0.5) * 0.1;
        m[i] = 0.001 + (next_lcg(&mut s) & 0xFFFF) as f64 / 65536000.0;
    }
    let dt = 0.01f64;
    let eps2 = 1e-4f64;
    for _ in 0..steps {
        for i in 0..n {
            let (xi, yi, zi, mi) = (x[i], y[i], z[i], m[i]);
            let (mut vxi, mut vyi, mut vzi) = (vx[i], vy[i], vz[i]);
            for j in (i + 1)..n {
                let dx = xi - x[j];
                let dy = yi - y[j];
                let dz = zi - z[j];
                let d2 = dx * dx + dy * dy + dz * dz + eps2;
                let dist = d2.sqrt();
                let mag = dt / (d2 * dist);
                let mj = m[j] * mag;
                let mi_m = mi * mag;
                vxi -= dx * mj;
                vyi -= dy * mj;
                vzi -= dz * mj;
                vx[j] += dx * mi_m;
                vy[j] += dy * mi_m;
                vz[j] += dz * mi_m;
            }
            vx[i] = vxi;
            vy[i] = vyi;
            vz[i] = vzi;
        }
        for i in 0..n {
            x[i] += dt * vx[i];
            y[i] += dt * vy[i];
            z[i] += dt * vz[i];
        }
    }
    let mut energy = 0.0f64;
    for i in 0..n {
        energy += 0.5 * m[i] * (vx[i] * vx[i] + vy[i] * vy[i] + vz[i] * vz[i]);
        for j in (i + 1)..n {
            let dx = x[i] - x[j];
            let dy = y[i] - y[j];
            let dz = z[i] - z[j];
            energy -= (m[i] * m[j]) / (dx * dx + dy * dy + dz * dz + eps2).sqrt();
        }
    }
    (energy.abs() * 1e9).round() as u64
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
    for _ in 0..warmup { black_box(run_kernel(256, 150)); }
    let mut times = Vec::with_capacity(iters);
    let mut checksum = 0u64;
    for _ in 0..iters {
        let t0 = Instant::now();
        checksum = black_box(run_kernel(256, 150));
        times.push(t0.elapsed().as_secs_f64() * 1000.0);
    }
    print!("{{\"kernel\":\"k7_nbody_numeric\",\"lang\":\"rust\",\"checksum\":{},\"warmup\":{},\"iters\":{},\"times_ms\":[", checksum, warmup, iters);
    for (idx, t) in times.iter().enumerate() {
        if idx > 0 { print!(","); }
        print!("{:.6}", t);
    }
    println!("]}}");
}
