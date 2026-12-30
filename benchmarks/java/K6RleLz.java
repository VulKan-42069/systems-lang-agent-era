public class K6RleLz {
    static long runKernel(byte[] src, byte[] comp, byte[] dec) {
        int cn = 0;
        int n = src.length;
        int i = 0;
        while (i < n) {
            int run = 1;
            while (i + run < n && src[i + run] == src[i] && run < 130) run++;
            if (run >= 3) {
                comp[cn++] = (byte) (128 + (run - 3));
                comp[cn++] = src[i];
                i += run;
            } else {
                int litStart = i;
                int litLen = 0;
                while (i < n && litLen < 128) {
                    if (i + 2 < n && src[i] == src[i + 1] && src[i] == src[i + 2]) break;
                    i++;
                    litLen++;
                }
                comp[cn++] = (byte) (litLen - 1);
                for (int k = 0; k < litLen; k++) comp[cn++] = src[litStart + k];
            }
        }
        int p = 0, dn = 0;
        while (p < cn) {
            int hdr = comp[p++] & 0xFF;
            if (hdr >= 128) {
                int run = (hdr - 128) + 3;
                byte val = comp[p++];
                for (int k = 0; k < run; k++) dec[dn++] = val;
            } else {
                int lit = hdr + 1;
                for (int k = 0; k < lit; k++) dec[dn++] = comp[p++];
            }
        }
        if (dn != n) return 0;
        long fnv = 0xcbf29ce484222325L;
        for (int k = 0; k < n; k++) {
            fnv ^= (long) (dec[k] & 0xFF);
            fnv *= 1099511628211L;
        }
        return (fnv ^ (long) cn) & 0x7FFFFFFFFFFFFFFFL;
    }

    public static void main(String[] args) {
        int warmup = 3, iters = 15;
        for (int i = 0; i + 1 < args.length; i++) {
            if (args[i].equals("--warmup")) warmup = Integer.parseInt(args[++i]);
            else if (args[i].equals("--iters")) iters = Integer.parseInt(args[++i]);
        }
        final int N = 8 * 1024 * 1024;
        byte[] src = new byte[N];
        int pos = 0;
        long s = 777777777L;
        while (pos < N) {
            s = s * 6364136223846793005L + 1442695040888963407L;
            long r = s >>> 32;
            long mode = r & 3L;
            int len = (int) (((r >>> 2) % 48L) + 1L);
            if (pos + len > N) len = N - pos;
            if (mode < 2) {
                byte v = (byte) ((r >>> 10) & 0xFFL);
                for (int k = 0; k < len; k++) src[pos++] = v;
            } else {
                for (int k = 0; k < len; k++) {
                    s = s * 6364136223846793005L + 1442695040888963407L;
                    src[pos++] = (byte) ((s >>> 32) & 0xFFL);
                }
            }
        }
        byte[] comp = new byte[N + (N / 64) + 1024];
        byte[] dec = new byte[N];

        long sink = 0;
        for (int w = 0; w < warmup; w++) sink ^= runKernel(src, comp, dec);

        double[] times = new double[iters];
        long checksum = 0;
        for (int it = 0; it < iters; it++) {
            long t0 = System.nanoTime();
            checksum = runKernel(src, comp, dec);
            long t1 = System.nanoTime();
            sink ^= checksum;
            times[it] = (t1 - t0) / 1e6;
        }
        if (sink == 42L && iters < 0) System.err.println(sink);
        StringBuilder sb = new StringBuilder();
        sb.append("{\"kernel\":\"k6_rle_lz\",\"lang\":\"java\",\"checksum\":").append(checksum)
          .append(",\"warmup\":").append(warmup).append(",\"iters\":").append(iters).append(",\"times_ms\":[");
        for (int i = 0; i < iters; i++) {
            if (i > 0) sb.append(',');
            sb.append(times[i]);
        }
        sb.append("]}");
        System.out.println(sb.toString());
    }
}
