import java.util.Arrays;

public class K5GraphBfs {
    static long runKernel(int[] rowPtr, int[] colIdx, int[] dist, int[] queue, int vCnt, int runs) {
        long acc = 0;
        for (int r = 0; r < runs; r++) {
            Arrays.fill(dist, -1);
            int root = (int) (((long) r * 104729L + 17L) % vCnt);
            int head = 0, tail = 0;
            dist[root] = 0;
            queue[tail++] = root;
            while (head < tail) {
                int u = queue[head++];
                int nd = dist[u] + 1;
                int e0 = rowPtr[u], e1 = rowPtr[u + 1];
                for (int e = e0; e < e1; e++) {
                    int v = colIdx[e];
                    if (dist[v] < 0) {
                        dist[v] = nd;
                        queue[tail++] = v;
                    }
                }
            }
            long runSum = 0;
            for (int u = 0; u < vCnt; u++) {
                if (dist[u] >= 0) {
                    runSum += (long) (dist[u] + 1) * (long) (u + 1);
                }
            }
            acc = (acc * 31L + runSum) & 0x7FFFFFFFFFFFFFFFL;
        }
        return acc;
    }

    public static void main(String[] args) {
        int warmup = 3, iters = 15;
        for (int i = 0; i + 1 < args.length; i++) {
            if (args[i].equals("--warmup")) warmup = Integer.parseInt(args[++i]);
            else if (args[i].equals("--iters")) iters = Integer.parseInt(args[++i]);
        }
        final int V = 150_000;
        final int DEG = 8;
        int[] rowPtr = new int[V + 1];
        int[] colIdx = new int[V * DEG];
        long s = 246813579L;
        for (int u = 0; u < V; u++) {
            rowPtr[u] = u * DEG;
            for (int k = 0; k < DEG; k++) {
                s = s * 6364136223846793005L + 1442695040888963407L;
                int v = (int) ((s >>> 32) % V);
                colIdx[u * DEG + k] = v;
            }
        }
        rowPtr[V] = V * DEG;

        int[] dist = new int[V];
        int[] queue = new int[V];

        long sink = 0;
        for (int w = 0; w < warmup; w++) sink ^= runKernel(rowPtr, colIdx, dist, queue, V, 12);

        double[] times = new double[iters];
        long checksum = 0;
        for (int it = 0; it < iters; it++) {
            long t0 = System.nanoTime();
            checksum = runKernel(rowPtr, colIdx, dist, queue, V, 12);
            long t1 = System.nanoTime();
            sink ^= checksum;
            times[it] = (t1 - t0) / 1e6;
        }
        if (sink == 42L && iters < 0) System.err.println(sink);
        StringBuilder sb = new StringBuilder();
        sb.append("{\"kernel\":\"k5_graph_bfs\",\"lang\":\"java\",\"checksum\":").append(checksum)
          .append(",\"warmup\":").append(warmup).append(",\"iters\":").append(iters).append(",\"times_ms\":[");
        for (int i = 0; i < iters; i++) {
            if (i > 0) sb.append(',');
            sb.append(times[i]);
        }
        sb.append("]}");
        System.out.println(sb.toString());
    }
}
