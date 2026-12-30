public class K1BinarySearch {
    static long state;
    static long nextLcg() {
        state = state * 6364136223846793005L + 1442695040888963407L;
        return state;
    }

    static long runKernel(long[] arr, long maxKey, int queries) {
        long s = 0x9E3779B97F4A7C15L;
        long acc = 0;
        int n = arr.length;
        for (int q = 0; q < queries; q++) {
            s = s * 6364136223846793005L + 1442695040888963407L;
            long key = (s & 0x3FFFFFFFFFFFFFFFL) % maxKey;
            int lo = 0, hi = n;
            while (lo < hi) {
                int mid = lo + ((hi - lo) >>> 1);
                if (arr[mid] < key) lo = mid + 1;
                else hi = mid;
            }
            acc = (acc * 31L + lo) & 0x7FFFFFFFFFFFFFFFL;
        }
        return acc;
    }

    public static void main(String[] args) {
        int warmup = 3, iters = 15;
        for (int i = 0; i + 1 < args.length; i++) {
            if (args[i].equals("--warmup")) warmup = Integer.parseInt(args[++i]);
            else if (args[i].equals("--iters")) iters = Integer.parseInt(args[++i]);
        }
        final int N = 2_000_000;
        final int Q = 5_000_000;
        long[] arr = new long[N];
        state = 123456789L;
        long cur = 7L;
        for (int i = 0; i < N; i++) {
            cur += (nextLcg() & 15L) + 1L;
            arr[i] = cur;
        }
        long maxKey = arr[N - 1] + 10L;

        long sink = 0;
        for (int w = 0; w < warmup; w++) sink ^= runKernel(arr, maxKey, Q);

        double[] times = new double[iters];
        long checksum = 0;
        for (int it = 0; it < iters; it++) {
            long t0 = System.nanoTime();
            checksum = runKernel(arr, maxKey, Q);
            long t1 = System.nanoTime();
            sink ^= checksum;
            times[it] = (t1 - t0) / 1e6;
        }
        if (sink == 42L && iters < 0) System.err.println(sink);
        StringBuilder sb = new StringBuilder();
        sb.append("{\"kernel\":\"k1_binary_search\",\"lang\":\"java\",\"checksum\":").append(checksum)
          .append(",\"warmup\":").append(warmup).append(",\"iters\":").append(iters).append(",\"times_ms\":[");
        for (int i = 0; i < iters; i++) {
            if (i > 0) sb.append(',');
            sb.append(times[i]);
        }
        sb.append("]}");
        System.out.println(sb.toString());
    }
}
