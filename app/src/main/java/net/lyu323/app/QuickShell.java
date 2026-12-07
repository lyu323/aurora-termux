package net.lyu323.app;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.Charset;
import java.util.concurrent.TimeUnit;

/**
 * 轻量命令执行器：调用 Android 自带的 /system/bin/sh。
 * 注意：这是「Android 系统 shell」，不是 Termux 的 Linux 用户态。
 * 完整环境请点首页的「打开完整终端」。不申请任何权限、不联网、不提权。
 */
public final class QuickShell {

    public static final class Result {
        public final String output;
        public final int exit;
        public final boolean timeout;
        Result(String o, int e, boolean t) { output = o; exit = e; timeout = t; }
    }

    private QuickShell() {}

    public static Result run(String command) {
        Process p = null;
        StringBuilder sb = new StringBuilder();
        boolean timedOut = false;
        try {
            p = new ProcessBuilder("/system/bin/sh", "-c", command)
                    .redirectErrorStream(true)
                    .start();
            BufferedReader r = new BufferedReader(new InputStreamReader(
                    p.getInputStream(), Charset.forName("UTF-8")));
            // 8 秒硬超时，避免卡死主线程之外的执行线程
            final Process fp = p;
            Thread watchdog = new Thread(new Runnable() {
                @Override public void run() {
                    try {
                        Thread.sleep(8000);
                        fp.destroyForcibly();
                    } catch (InterruptedException ignored) {}
                }
            });
            watchdog.setDaemon(true);
            watchdog.start();
            String line;
            int lines = 0;
            while ((line = r.readLine()) != null && lines < 400) {
                sb.append(line).append('\n');
                lines++;
            }
            boolean done = p.waitFor(9, TimeUnit.SECONDS);
            if (!done) { p.destroyForcibly(); timedOut = true; }
            return new Result(sb.toString().trim(), p.exitValue(), timedOut);
        } catch (Exception e) {
            return new Result("执行失败：" + e.getClass().getSimpleName()
                    + " " + (e.getMessage() == null ? "" : e.getMessage()), -1, false);
        } finally {
            if (p != null) p.destroy();
        }
    }
}
