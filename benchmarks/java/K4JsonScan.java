import java.nio.charset.StandardCharsets;

public class K4JsonScan {
    static long runKernel(byte[] data) {
        long[] regSum = new long[4];
        long okCnt = 0;
        int n = data.length;
        int i = 0;
        while (i < n) {
            int lineEnd = i;
            while (lineEnd < n && data[lineEnd] != '\n') lineEnd++;
            int p = i;
            long id = 0, val = 0, ok = 0;
            int reg = 0;
            while (p < lineEnd) {
                if (data[p] == '"') {
                    p++;
                    int ks = p;
                    while (p < lineEnd && data[p] != '"') p++;
                    int kl = p - ks;
                    if (p < lineEnd) p++;
                    if (p < lineEnd && data[p] == ':') p++;
                    if (kl == 2 && data[ks] == 'i' && data[ks + 1] == 'd') {
                        long v = 0;
                        while (p < lineEnd && data[p] >= '0' && data[p] <= '9') { v = v * 10 + (data[p] - '0'); p++; }
                        id = v;
                    } else if (kl == 6 && data[ks] == 'r') {
                        if (p < lineEnd && data[p] == '"') p++;
                        if (p + 1 < lineEnd) {
                            byte c0 = data[p], c1 = data[p + 1];
                            if (c0 == 'M' && c1 == 'Y') reg = 0;
                            else if (c0 == 'J' && c1 == 'P') reg = 1;
                            else if (c0 == 'U' && c1 == 'S') reg = 2;
                            else reg = 3;
                        }
                        while (p < lineEnd && data[p] != '"') p++;
                        if (p < lineEnd) p++;
                    } else if (kl == 3 && data[ks] == 'v') {
                        long v = 0;
                        while (p < lineEnd && data[p] >= '0' && data[p] <= '9') { v = v * 10 + (data[p] - '0'); p++; }
                        val = v;
                    } else if (kl == 2 && data[ks] == 'o' && data[ks + 1] == 'k') {
                        long v = 0;
                        while (p < lineEnd && data[p] >= '0' && data[p] <= '9') { v = v * 10 + (data[p] - '0'); p++; }
                        ok = v;
                    }
                } else {
                    p++;
                }
            }
            if (ok == 1) {
                regSum[reg] += val + (id & 255L);
                okCnt++;
            }
            i = lineEnd + 1;
        }
        long acc = okCnt;
        for (int r = 0; r < 4; r++) acc = (acc * 1315423911L + regSum[r]) & 0x7FFFFFFFFFFFFFFFL;
        return acc;
    }

    public static void main(String[] args) {
        int warmup = 3, iters = 15;
        for (int i = 0; i + 1 < args.length; i++) {
            if (args[i].equals("--warmup")) warmup = Integer.parseInt(args[++i]);
            else if (args[i].equals("--iters")) iters = Integer.parseInt(args[++i]);
        }
        final int LINES = 150_000;
        String[] regs = {"MY", "JP", "US", "DE"};
        StringBuilder text = new StringBuilder(LINES * 48);
        long s = 135792468L;
        for (int k = 0; k < LINES; k++) {
            s = s * 6364136223846793005L + 1442695040888963407L;
            long r1 = s;
            s = s * 6364136223846793005L + 1442695040888963407L;
            long r2 = s;
            int reg = (int) ((r1 >>> 32) & 3L);
            long val = (r2 >>> 32) % 100000L;
            long ok = (r1 >>> 40) & 1L;
            text.append("{\"id\":").append(k)
                .append(",\"region\":\"").append(regs[reg])
                .append("\",\"val\":").append(val)
                .append(",\"ok\":").append(ok).append("}\n");
        }
        byte[] data = text.toString().getBytes(StandardCharsets.UTF_8);

        long sink = 0;
        for (int w = 0; w < warmup; w++) sink ^= runKernel(data);

        double[] times = new double[iters];
        long checksum = 0;
        for (int it = 0; it < iters; it++) {
            long t0 = System.nanoTime();
            checksum = runKernel(data);
            long t1 = System.nanoTime();
            sink ^= checksum;
            times[it] = (t1 - t0) / 1e6;
        }
        if (sink == 42L && iters < 0) System.err.println(sink);
        StringBuilder sb = new StringBuilder();
        sb.append("{\"kernel\":\"k4_json_scan\",\"lang\":\"java\",\"checksum\":").append(checksum)
          .append(",\"warmup\":").append(warmup).append(",\"iters\":").append(iters).append(",\"times_ms\":[");
        for (int i = 0; i < iters; i++) {
            if (i > 0) sb.append(',');
            sb.append(times[i]);
        }
        sb.append("]}");
        System.out.println(sb.toString());
    }
}
