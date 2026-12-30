use std::hint::black_box;
use std::time::Instant;

#[inline(always)]
fn next_lcg(s: &mut u64) -> u64 {
    *s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
    *s
}

fn insertion_sort(a: &mut [u64], lo: usize, hi: usize) {
    for i in (lo + 1)..=hi {
        let key = a[i];
        let mut j = i;
        while j > lo && a[j - 1] > key {
            a[j] = a[j - 1];
            j -= 1;
        }
        a[j] = key;
    }
}

fn quicksort(a: &mut [u64]) {
    if a.len() <= 1 { return; }
    let mut stk: Vec<usize> = Vec::with_capacity(128);
    stk.push(0);
    stk.push(a.len() - 1);
    while let Some(hi) = stk.pop() {
        let lo = stk.pop().unwrap();
        if hi - lo <= 16 {
            insertion_sort(a, lo, hi);
            continue;
        }
        let mid = lo + ((hi - lo) >> 1);
        if a[mid] < a[lo] { a.swap(lo, mid); }
        if a[hi] < a[lo] { a.swap(lo, hi); }
        if a[hi] < a[mid] { a.swap(mid, hi); }
        let pivot = a[mid];
        let mut i = lo;
        let mut j = hi;
        loop {
            while a[i] < pivot { i += 1; }
            while a[j] > pivot { j -= 1; }
            if i >= j { break; }
            a.swap(i, j);
            i += 1;
            j -= 1;
        }
        if j > lo { stk.push(lo); stk.push(j); }
        if j + 1 < hi { stk.push(j + 1); stk.push(hi); }
    }
}

fn run_kernel(base: &[u64], work: &mut [u64]) -> u64 {
    work.copy_from_slice(base);
    quicksort(work);
    let mut acc: u64 = 0;
    for i in 0..work.len() {
        if i > 0 && work[i - 1] > work[i] { return 0; }
        acc = acc.wrapping_mul(1315423911).wrapping_add(work[i]) & 0x7FFFFFFFFFFFFFFF;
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
    let n = 500_000usize;
    let mut base = Vec::with_capacity(n);
    let mut s = 987654321u64;
    for _ in 0..n { base.push(next_lcg(&mut s) & 0x3FFFFFFFFFFFFFFF); }
    let mut work = vec![0u64; n];

    for _ in 0..warmup { black_box(run_kernel(&base, &mut work)); }
    let mut times = Vec::with_capacity(iters);
    let mut checksum = 0u64;
    for _ in 0..iters {
        let t0 = Instant::now();
        checksum = black_box(run_kernel(&base, &mut work));
        times.push(t0.elapsed().as_secs_f64() * 1000.0);
    }
    print!("{{\"kernel\":\"k2_quicksort\",\"lang\":\"rust\",\"checksum\":{},\"warmup\":{},\"iters\":{},\"times_ms\":[", checksum, warmup, iters);
    for (idx, t) in times.iter().enumerate() {
        if idx > 0 { print!(","); }
        print!("{:.6}", t);
    }
    println!("]}}");
}
