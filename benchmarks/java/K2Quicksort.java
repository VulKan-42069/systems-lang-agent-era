public class K2Quicksort {
    static void insertionSort(long[] a, int lo, int hi) {
        for (int i = lo + 1; i <= hi; i++) {
            long key = a[i];
            int j = i;
            while (j > lo && a[j - 1] > key) {
                a[j] = a[j - 1];
                j--;
            }
            a[j] = key;
        }
    }

    static void quicksort(long[] a) {
        if (a.length <= 1) return;
        int[] stk = new int[256];
        int sp = 0;
        stk[sp++] = 0;
        stk[sp++] = a.length - 1;
        while (sp > 0) {
            int hi = stk[--sp];
            int lo = stk[--sp];
            if (hi - lo <= 16) {
                insertionSort(a, lo, hi);
                continue;
            }
            int mid = lo + ((hi - lo) >>> 1);
            if (a[mid] < a[lo]) { long t = a[lo]; a[lo] = a[mid]; a[mid] = t; }
            if (a[hi] < a[lo]) { long t = a[lo]; a[lo] = a[hi]; a[hi] = t; }
            if (a[hi] < a[mid]) { long t = a[mid]; a[mid] = a[hi]; a[hi] = t; }
            long pivot = a[mid];
            int i = lo, j = hi;
            while (true) {
                while (a[i] < pivot) i++;
                while (a[j] > pivot) j--;
                if (i >= j) break;
                long t = a[i]; a[i] = a[j]; a[j] = t;
                i++;
                j--;
            }
            if (sp + 4 > stk.length) {
                int[] ns = new int[stk.length * 2];
                System.arraycopy(stk, 0, ns, 0, sp);
                stk = ns;
            }
            if (j > lo) { stk[sp++] = lo; stk[sp++] = j; }
            if (j + 1 < hi) { stk[sp++] = j + 1; stk[sp++] = hi; }
        }
    }

    static long runKernel(long[] base, long[] work) {
        System.arraycopy(base, 0, work, 0, base.length);
        quicksort(work);
        long acc = 0;
        for (int i = 0; i < work.length; i++) {
            if (i > 0 && work[i - 1] > work[i]) return 0;
            acc = (acc * 1315423911L + work[i]) & 0x7FFFFFFFFFFFFFFFL;
        }
        return acc;
    }

    public static void main(String[] args) {
        int warmup = 3, iters = 15;
        for (int i = 0; i + 1 < args.length; i++) {
            if (args[i].equals("--warmup")) warmup = Integer.parseInt(args[++i]);
            else if (args[i].equals("--iters")) iters = Integer.parseInt(args[++i]);
        }
        final int N = 500_000;
        long[] base = new long[N];
        long[] work = new long[N];
        long s = 987654321L;
        for (int i = 0; i < N; i++) {
            s = s * 6364136223846793005L + 1442695040888963407L;
            base[i] = s & 0x3FFFFFFFFFFFFFFFL;
        }

        long sink = 0;
        for (int w = 0; w < warmup; w++) sink ^= runKernel(base, work);

        double[] times = new double[iters];
        long checksum = 0;
        for (int it = 0; it < iters; it++) {
            long t0 = System.nanoTime();
            checksum = runKernel(base, work);
            long t1 = System.nanoTime();
            sink ^= checksum;
            times[it] = (t1 - t0) / 1e6;
        }
        if (sink == 42L && iters < 0) System.err.println(sink);
        StringBuilder sb = new StringBuilder();
        sb.append("{\"kernel\":\"k2_quicksort\",\"lang\":\"java\",\"checksum\":").append(checksum)
          .append(",\"warmup\":").append(warmup).append(",\"iters\":").append(iters).append(",\"times_ms\":[");
        for (int i = 0; i < iters; i++) {
            if (i > 0) sb.append(',');
            sb.append(times[i]);
        }
        sb.append("]}");
        System.out.println(sb.toString());
    }
}
