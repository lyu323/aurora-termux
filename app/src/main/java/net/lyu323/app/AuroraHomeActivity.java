package net.lyu323.app;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

/**
 * 极光终端图形主页。
 * 设计：顶部 AppBar + 中部四页（切 visibility，不重建 View）+ 底部悬浮胶囊玻璃 Dock。
 * Dock 只响应点按切页，没有长按、没有水滴透镜（按之前几轮的要求彻底移除）。
 */
public class AuroraHomeActivity extends Activity {

    private static final String PKG = "net.lyu323";
    private static final String PREFIX = "/data/data/net.lyu323/files/usr";

    private final Handler ui = new Handler(Looper.getMainLooper());
    private LinearLayout[] pages = new LinearLayout[4];
    private TextView[] tabs = new TextView[4];
    private int current = 0;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(AuroraUi.BG);
        root.setPadding(AuroraUi.dp(this, 16), AuroraUi.dp(this, 22),
                AuroraUi.dp(this, 16), AuroraUi.dp(this, 12));

        root.addView(appBar());
        root.addView(AuroraUi.space(this, 14));

        FrameLayout stage = new FrameLayout(this);
        for (int i = 0; i < 4; i++) {
            LinearLayout p = new LinearLayout(this);
            p.setOrientation(LinearLayout.VERTICAL);
            ScrollView sv = new ScrollView(this);
            sv.setFillViewport(true);
            sv.setVerticalScrollBarEnabled(false);
            sv.addView(p, new ViewGroup.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT));
            stage.addView(sv, new FrameLayout.LayoutParams(
                    FrameLayout.LayoutParams.MATCH_PARENT,
                    FrameLayout.LayoutParams.MATCH_PARENT));
            pages[i] = p;
            sv.setVisibility(i == 0 ? View.VISIBLE : View.GONE);
        }
        root.addView(stage, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));
        root.addView(AuroraUi.space(this, 10));
        root.addView(dock());

        buildHome();
        buildShell();
        buildPackages();
        buildAbout();
        setContentView(root);
        select(0);
    }

    // ---------- 顶部 ----------
    private View appBar() {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        TextView title = AuroraUi.text(this, "极光终端", 23, AuroraUi.TEXT, true);
        TextView sub = AuroraUi.text(this,
                "基于 Termux 上游 · 独立包名 · 可与官方共存", 12, AuroraUi.SUB, false);
        sub.setPadding(0, AuroraUi.dp(this, 3), 0, 0);
        l.addView(title);
        l.addView(sub);
        LinearLayout bar = new LinearLayout(this);
        bar.setOrientation(LinearLayout.HORIZONTAL);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.addView(l, new LinearLayout.LayoutParams(0,
                LinearLayout.LayoutParams.WRAP_CONTENT, 1f));
        TextView chip = AuroraUi.chip(this, "v1.0.0");
        bar.addView(chip);
        return bar;
    }

    // ---------- 底部玻璃 Dock ----------
    private View dock() {
        LinearLayout d = new LinearLayout(this);
        d.setOrientation(LinearLayout.HORIZONTAL);
        d.setGravity(Gravity.CENTER_VERTICAL);
        d.setPadding(AuroraUi.dp(this, 8), AuroraUi.dp(this, 8),
                AuroraUi.dp(this, 8), AuroraUi.dp(this, 8));
        GradientDrawable g = AuroraUi.glass(0xE6101A2B, AuroraUi.LINE,
                AuroraUi.dp(this, 26), AuroraUi.dp(this, 1));
        d.setBackgroundDrawable(g);
        String[] names = {"首页", "命令", "扩展", "关于"};
        for (int i = 0; i < 4; i++) {
            final int idx = i;
            TextView t = AuroraUi.text(this, names[i], 13, AuroraUi.SUB, true);
            t.setGravity(Gravity.CENTER);
            t.setPadding(AuroraUi.dp(this, 6), AuroraUi.dp(this, 10),
                    AuroraUi.dp(this, 6), AuroraUi.dp(this, 10));
            t.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) { select(idx); }
            });
            d.addView(t, new LinearLayout.LayoutParams(0,
                    LinearLayout.LayoutParams.WRAP_CONTENT, 1f));
            tabs[i] = t;
        }
        LinearLayout outer = new LinearLayout(this);
        outer.setPadding(AuroraUi.dp(this, 2), 0, AuroraUi.dp(this, 2), AuroraUi.dp(this, 2));
        outer.addView(d, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT));
        return outer;
    }

    private void select(int i) {
        current = i;
        for (int k = 0; k < 4; k++) {
            ((View) pages[k].getParent()).setVisibility(k == i ? View.VISIBLE : View.GONE);
            tabs[k].setTextColor(k == i ? AuroraUi.MINT : AuroraUi.SUB);
            tabs[k].setBackgroundDrawable(k == i
                    ? AuroraUi.glass(0x332A3B55, 0x00000000, AuroraUi.dp(this, 16), 0)
                    : null);
        }
    }

    // ---------- 页 1：首页 ----------
    private void buildHome() {
        LinearLayout p = pages[0];
        LinearLayout c = AuroraUi.card(this);
        c.addView(AuroraUi.sectionRow(this, "当前状态"));
        c.addView(AuroraUi.text(this, "包名  " + PKG, 13, AuroraUi.TEXT, false));
        c.addView(AuroraUi.text(this, "PREFIX  " + PREFIX, 12, AuroraUi.SUB, false));
        c.addView(AuroraUi.text(this, "签名  独立证书（非官方 Termux）", 12, AuroraUi.SUB, false));
        c.addView(AuroraUi.text(this, "共存  ✅ 不需要卸载官方版", 12, AuroraUi.MINT, true));
        p.addView(c, AuroraUi.lp(14, this));

        LinearLayout c2 = AuroraUi.card(this);
        c2.addView(AuroraUi.sectionRow(this, "完整 Linux 终端"));
        c2.addView(AuroraUi.text(this,
                "首次启动会解压改写过的 bootstrap，之后就是完整 Termux 环境：pkg / apt / python / node 都能装。",
                13, AuroraUi.SUB, false));
        c2.addView(AuroraUi.space(this, 12));
        TextView open = AuroraUi.button(this, "▶  打开完整终端", true);
        open.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                startActivity(new Intent(AuroraHomeActivity.this, TermuxActivity.class));
            }
        });
        c2.addView(open);
        p.addView(c2, AuroraUi.lp(14, this));

        LinearLayout c3 = AuroraUi.card(this);
        c3.addView(AuroraUi.sectionRow(this, "快捷入口"));
        String[] labels = {"系统 Shell", "常用扩展包", "法律与来源"};
        final int[] targets = {1, 2, 3};
        for (int i = 0; i < labels.length; i++) {
            final int t = targets[i];
            TextView b = AuroraUi.button(this, labels[i], false);
            b.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) { select(t); }
            });
            LinearLayout.LayoutParams lp = AuroraUi.lp(8, this);
            c3.addView(b, lp);
        }
        p.addView(c3, AuroraUi.lp(10, this));
    }

    // ---------- 页 2：命令 ----------
    private void buildShell() {
        LinearLayout p = pages[1];
        LinearLayout c = AuroraUi.card(this);
        c.addView(AuroraUi.sectionRow(this, "⚡ 系统 Shell（真执行）"));
        c.addView(AuroraUi.text(this,
                "走 /system/bin/sh，点一下就出结果。不是 Termux 环境，没有 pkg / python。",
                12, AuroraUi.SUB, false));
        c.addView(AuroraUi.space(this, 10));
        final EditText input = new EditText(this);
        input.setHint("输入命令，例如  uname -a");
        input.setTextColor(AuroraUi.TEXT);
        input.setHintTextColor(AuroraUi.SUB);
        input.setBackgroundDrawable(AuroraUi.glass(AuroraUi.CARD_HI, AuroraUi.LINE,
                AuroraUi.dp(this, 12), AuroraUi.dp(this, 1)));
        input.setPadding(AuroraUi.dp(this, 12), AuroraUi.dp(this, 10),
                AuroraUi.dp(this, 12), AuroraUi.dp(this, 10));
        input.setText("uname -a; echo ---; getprop ro.product.model");
        c.addView(input, AuroraUi.lp(10, this));
        final TextView out = AuroraUi.text(this, "输出会显示在这里", 12, AuroraUi.MINT, false);
        out.setPadding(AuroraUi.dp(this, 12), AuroraUi.dp(this, 12),
                AuroraUi.dp(this, 12), AuroraUi.dp(this, 12));
        out.setBackgroundDrawable(AuroraUi.glass(0xFF08111F, AuroraUi.LINE,
                AuroraUi.dp(this, 12), AuroraUi.dp(this, 1)));
        TextView run = AuroraUi.button(this, "▶ 运行", true);
        run.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                final String cmd = input.getText().toString();
                out.setText("执行中…");
                new Thread(new Runnable() {
                    @Override public void run() {
                        final QuickShell.Result r = QuickShell.run(cmd);
                        ui.post(new Runnable() {
                            @Override public void run() {
                                out.setText((r.output == null || r.output.length() == 0
                                        ? "(无输出)" : r.output)
                                        + "\n\n退出码 " + r.exit
                                        + (r.timeout ? " · 已超时强杀" : ""));
                            }
                        });
                    }
                }).start();
            }
        });
        c.addView(run, AuroraUi.lp(10, this));
        c.addView(out);
        p.addView(c, AuroraUi.lp(14, this));

        LinearLayout c2 = AuroraUi.card(this);
        c2.addView(AuroraUi.sectionRow(this, "📋 复制到完整终端"));
        c2.addView(AuroraUi.text(this,
                "点一下复制命令并打开终端，长按输入框粘贴回车即可在完整 Linux 环境里跑。",
                12, AuroraUi.SUB, false));
        c2.addView(AuroraUi.space(this, 8));
        String[] cmds = {"pkg update", "pkg install python", "pkg install nodejs",
                "python --version", "uname -a", "termux-setup-storage"};
        for (final String s : cmds) {
            TextView chip = AuroraUi.chip(this, s);
            chip.setTextColor(AuroraUi.TEXT);
            chip.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) { copyAndOpen(s); }
            });
            LinearLayout.LayoutParams lp = AuroraUi.lp(6, this);
            c2.addView(chip, lp);
        }
        p.addView(c2, AuroraUi.lp(10, this));
    }

    private void copyAndOpen(String cmd) {
        ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
        if (cm != null) cm.setPrimaryClip(ClipData.newPlainText("cmd", cmd));
        Toast.makeText(this, "已复制：" + cmd + "\n粘贴回车即可运行", Toast.LENGTH_SHORT).show();
        startActivity(new Intent(this, TermuxActivity.class));
    }

    // ---------- 页 3：扩展 ----------
    private void buildPackages() {
        LinearLayout p = pages[2];
        LinearLayout c = AuroraUi.card(this);
        c.addView(AuroraUi.sectionRow(this, "常用运行时（在完整终端里装）"));
        c.addView(AuroraUi.text(this,
                "官方 apt 源照常可用；bootstrap 里的硬编码路径已等长改写为本 App 私有目录。",
                12, AuroraUi.SUB, false));
        c.addView(AuroraUi.space(this, 8));
        String[] items = {
                "Python   ·  pkg install python",
                "Node.js  ·  pkg install nodejs",
                "Go       ·  pkg install golang",
                "Rust     ·  pkg install rust",
                "Java     ·  pkg install openjdk-17",
                "Clang    ·  pkg install clang",
                "Git      ·  pkg install git",
        };
        for (final String s : items) {
            TextView chip = AuroraUi.chip(this, s);
            chip.setTextColor(AuroraUi.TEXT);
            chip.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) {
                    String cmd = s.substring(s.indexOf("pkg install"));
                    copyAndOpen(cmd);
                }
            });
            c.addView(chip, AuroraUi.lp(6, this));
        }
        p.addView(c, AuroraUi.lp(14, this));

        LinearLayout c2 = AuroraUi.card(this);
        c2.addView(AuroraUi.sectionRow(this, "边界（如实说）"));
        c2.addView(AuroraUi.text(this,
                "· 官方 Termux:API / Boot / Widget 插件不兼容本版（包名与签名都不同）\n"
                        + "· 外部 App 调 RUN_COMMAND 要改用 net.lyu323.permission.RUN_COMMAND\n"
                        + "· Docker / systemd / MySQL 这类重服务在 Android 上仍跑不了\n"
                        + "· 图形页的系统 Shell 与完整终端是两个不同的环境",
                12, AuroraUi.WARN, false));
        p.addView(c2, AuroraUi.lp(10, this));
    }

    // ---------- 页 4：关于 ----------
    private void buildAbout() {
        LinearLayout p = pages[3];
        LinearLayout c = AuroraUi.card(this);
        c.addView(AuroraUi.sectionRow(this, "法律声明"));
        c.addView(AuroraUi.text(this,
                "极光终端 v1.0.0\n"
                        + "基于 termux/termux-app（GPL-3.0-only）修改，修改日期 2026-12-07。\n"
                        + "本作品整体同样以 GPL-3.0-only 授权，完整源码见本仓库。\n"
                        + "terminal-emulator / terminal-view 源自 Apache-2.0 的 Android Terminal Emulator；\n"
                        + "termux-shared 依其目录内 LICENSE 单独授权。",
                12, AuroraUi.TEXT, false));
        p.addView(c, AuroraUi.lp(14, this));

        LinearLayout c2 = AuroraUi.card(this);
        c2.addView(AuroraUi.sectionRow(this, "为什么不会和官方冲突"));
        c2.addView(AuroraUi.text(this,
                "上游官方包名与本版 net.lyu323 等长（都是 10 字符）。\n"
                        + "等长让 bootstrap 里的硬编码绝对路径可以直接字节替换，\n"
                        + "不用重编译整套 termux-packages。\n\n"
                        + "签名用本仓库 signing/aurora.jks 固定下来，后续版本可覆盖升级；\n"
                        + "包名不同 + 去掉 sharedUserId = 不需要卸载官方 Termux，也不抢它的插件。",
                12, AuroraUi.SUB, false));
        p.addView(c2, AuroraUi.lp(14, this));

        LinearLayout c3 = AuroraUi.card(this);
        c3.addView(AuroraUi.sectionRow(this, "上游"));
        c3.addView(AuroraUi.text(this,
                "https://github.com/termux/termux-app\n"
                        + "https://github.com/termux/termux-packages",
                12, AuroraUi.BLUE, false));
        p.addView(c3, AuroraUi.lp(10, this));
    }
}
