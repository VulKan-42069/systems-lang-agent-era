public class K3Crc32Hash {
    static long runKernel(byte[] buf, int[] table, int passes) {
        int crc = 0xFFFFFFFF;
        long fnv = 0xcbf29ce484222325L;
        int n = buf.length;
        for (int p = 0; p < passes; p++) {
            for (int i = 0; i < n; i++) {
                int b = buf[i] & 0xFF;
                crc = (crc >>> 8) ^ table[(crc ^ b) & 0xFF];
                fnv ^= (long) b;
                fnv *= 1099511628211L;
            }
        }
        crc ^= 0xFFFFFFFF;
        long crcU = Integer.toUnsignedLong(crc);
        return (fnv ^ (crcU << 16)) & 0x7FFFFFFFFFFFFFFFL;
    }

    public static void main(String[] args) {
        int warmup = 3, iters = 15;
        for (int i = 0; i + 1 < args.length; i++) {
            if (args[i].equals("--warmup")) warmup = Integer.parseInt(args[++i]);
            else if (args[i].equals("--iters")) iters = Integer.parseInt(args[++i]);
        }
        int[] table = new int[256];
        for (int i = 0; i < 256; i++) {
            int c = i;
            for (int k = 0; k < 8; k++) c = ((c & 1) != 0) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
            table[i] = c;
        }
        final int N = 16 * 1024 * 1024;
        byte[] buf = new byte[N];
        long s = 42424242L;
        for (int i = 0; i < N; i++) {
            s = s * 6364136223846793005L + 1442695040888963407L;
            buf[i] = (byte) ((s >>> 32) & 0xFFL);
        }

        long sink = 0;
        for (int w = 0; w < warmup; w++) sink ^= runKernel(buf, table, 5);

        double[] times = new double[iters];
        long checksum = 0;
        for (int it = 0; it < iters; it++) {
            long t0 = System.nanoTime();
            checksum = runKernel(buf, table, 5);
            long t1 = System.nanoTime();
            sink ^= checksum;
            times[it] = (t1 - t0) / 1e6;
        }
        if (sink == 42L && iters < 0) System.err.println(sink);
        StringBuilder sb = new StringBuilder();
        sb.append("{\"kernel\":\"k3_crc32_hash\",\"lang\":\"java\",\"checksum\":").append(checksum)
          .append(",\"warmup\":").append(warmup).append(",\"iters\":").append(iters).append(",\"times_ms\":[");
        for (int i = 0; i < iters; i++) {
            if (i > 0) sb.append(',');
            sb.append(times[i]);
        }
        sb.append("]}");
        System.out.println(sb.toString());
    }
}
