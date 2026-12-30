public class K7NbodyNumeric {
    static long nextLcg(long[] s) {
        s[0] = s[0] * 6364136223846793005L + 1442695040888963407L;
        return s[0];
    }

    static long runKernel(int n, int steps) {
        double[] x = new double[n], y = new double[n], z = new double[n];
        double[] vx = new double[n], vy = new double[n], vz = new double[n], m = new double[n];
        long[] s = {31415926535L};
        for (int i = 0; i < n; i++) {
            x[i] = (double) (nextLcg(s) & 0xFFFFFL) / 1048576.0 - 0.5;
            y[i] = (double) (nextLcg(s) & 0xFFFFFL) / 1048576.0 - 0.5;
            z[i] = (double) (nextLcg(s) & 0xFFFFFL) / 1048576.0 - 0.5;
            vx[i] = ((double) (nextLcg(s) & 0xFFFFFL) / 1048576.0 - 0.5) * 0.1;
            vy[i] = ((double) (nextLcg(s) & 0xFFFFFL) / 1048576.0 - 0.5) * 0.1;
            vz[i] = ((double) (nextLcg(s) & 0xFFFFFL) / 1048576.0 - 0.5) * 0.1;
            m[i] = 0.001 + (double) (nextLcg(s) & 0xFFFFL) / 65536000.0;
        }
        final double dt = 0.01;
        final double eps2 = 1e-4;
        for (int st = 0; st < steps; st++) {
            for (int i = 0; i < n; i++) {
                double xi = x[i], yi = y[i], zi = z[i], mi = m[i];
                double vxi = vx[i], vyi = vy[i], vzi = vz[i];
                for (int j = i + 1; j < n; j++) {
                    double dx = xi - x[j];
                    double dy = yi - y[j];
                    double dz = zi - z[j];
                    double d2 = dx * dx + dy * dy + dz * dz + eps2;
                    double dist = Math.sqrt(d2);
                    double mag = dt / (d2 * dist);
                    double mj = m[j] * mag;
                    double miM = mi * mag;
                    vxi -= dx * mj;
                    vyi -= dy * mj;
                    vzi -= dz * mj;
                    vx[j] += dx * miM;
                    vy[j] += dy * miM;
                    vz[j] += dz * miM;
                }
                vx[i] = vxi;
                vy[i] = vyi;
                vz[i] = vzi;
            }
            for (int i = 0; i < n; i++) {
                x[i] += dt * vx[i];
                y[i] += dt * vy[i];
                z[i] += dt * vz[i];
            }
        }
        double energy = 0.0;
        for (int i = 0; i < n; i++) {
            energy += 0.5 * m[i] * (vx[i] * vx[i] + vy[i] * vy[i] + vz[i] * vz[i]);
            for (int j = i + 1; j < n; j++) {
                double dx = x[i] - x[j];
                double dy = y[i] - y[j];
                double dz = z[i] - z[j];
                energy -= (m[i] * m[j]) / Math.sqrt(dx * dx + dy * dy + dz * dz + eps2);
            }
        }
        return Math.round(Math.abs(energy) * 1e9);
    }

    public static void main(String[] args) {
        int warmup = 3, iters = 15;
        for (int i = 0; i + 1 < args.length; i++) {
            if (args[i].equals("--warmup")) warmup = Integer.parseInt(args[++i]);
            else if (args[i].equals("--iters")) iters = Integer.parseInt(args[++i]);
        }
        long sink = 0;
        for (int w = 0; w < warmup; w++) sink ^= runKernel(256, 150);

        double[] times = new double[iters];
        long checksum = 0;
        for (int it = 0; it < iters; it++) {
            long t0 = System.nanoTime();
            checksum = runKernel(256, 150);
            long t1 = System.nanoTime();
            sink ^= checksum;
            times[it] = (t1 - t0) / 1e6;
        }
        if (sink == 42L && iters < 0) System.err.println(sink);
        StringBuilder sb = new StringBuilder();
        sb.append("{\"kernel\":\"k7_nbody_numeric\",\"lang\":\"java\",\"checksum\":").append(checksum)
          .append(",\"warmup\":").append(warmup).append(",\"iters\":").append(iters).append(",\"times_ms\":[");
        for (int i = 0; i < iters; i++) {
            if (i > 0) sb.append(',');
            sb.append(times[i]);
        }
        sb.append("]}");
        System.out.println(sb.toString());
    }
}
