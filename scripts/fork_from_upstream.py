#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 termux/termux-app 上游源码派生「极光终端 / AuroraTermux」。

核心技巧：新包名 net.lyu323 与官方 com.termux 恰好都是 10 个字符。
因此不仅 Java/XML 可以整串替换，官方 bootstrap 二进制里硬编码的
/data/data/com.termux/files/usr 也能做「等长字节替换」，不必重编译
整套 termux-packages（那需要 Docker + NDK + 数小时）。

用法：python3 tools/fork.py
输出：/data/workspace/aurora-termux/
"""
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UP = os.path.join(ROOT, "termux-app-upstream")
OUT = os.path.join(ROOT, "aurora-termux")
PAYLOAD = os.path.join(ROOT, "tools", "payload")

OLD = b"com.termux"
NEW = b"net.lyu323"
OLD_UNDER = b"com_termux"
NEW_UNDER = b"net_lyu323"
assert len(OLD) == len(NEW), "包名必须等长，bootstrap 才能字节级替换"
assert len(OLD_UNDER) == len(NEW_UNDER), "JNI 前缀必须等长"

TEXT_EXT = {
    ".java", ".xml", ".gradle", ".properties", ".md", ".txt", ".sh",
    ".c", ".h", ".S", ".yml", ".yaml", ".json", ".pro", ".svg",
    ".cfg", ".ini", ".kt", ".kts",
}


def log(*a):
    print("[fork]", *a)


def copy_plain(src, dst):
    """只复制文件内容，不碰 chmod/utime（沙盒里 copystat 会 EPERM）。"""
    os.makedirs(dst, exist_ok=True)
    for name in os.listdir(src):
        s, d = os.path.join(src, name), os.path.join(dst, name)
        if os.path.islink(s):
            try:
                os.symlink(os.readlink(s), d)
            except OSError:
                pass
        elif os.path.isdir(s):
            copy_plain(s, d)
        else:
            shutil.copyfile(s, d)


def prepare():
    if not os.path.isdir(UP):
        sys.exit("缺少上游源码：%s" % UP)
    shutil.rmtree(OUT, ignore_errors=True)
    copy_plain(UP, OUT)
    # 上游自带 workflows 会误触发，换成本项目的
    wf = os.path.join(OUT, ".github", "workflows")
    shutil.rmtree(wf, ignore_errors=True)
    os.makedirs(wf, exist_ok=True)
    log("复制上游源码完成")


def replace_text():
    n, f = 0, 0
    for dp, dn, fn in os.walk(OUT):
        for name in fn:
            p = os.path.join(dp, name)
            if os.path.splitext(name)[1].lower() not in TEXT_EXT:
                continue
            try:
                raw = open(p, "rb").read()
            except OSError:
                continue
            if OLD not in raw and OLD_UNDER not in raw:
                continue
            raw = raw.replace(OLD, NEW).replace(OLD_UNDER, NEW_UNDER)
            open(p, "wb").write(raw)
            n += 1
            f += 1
    # MAVEN_FIX: 上游 JitPack 依赖的 groupId 不是应用包名，不能被全局替换误伤
    for dp, dn, fn in os.walk(OUT):
        for name in fn:
            p = os.path.join(dp, name)
            if os.path.splitext(name)[1].lower() not in {".gradle", ".java", ".xml", ".properties"}:
                continue
            try:
                raw = open(p, "rb").read()
            except OSError:
                continue
            o = raw
            raw = raw.replace(b'"net.lyu323:termux-am-library:v2.0.0"',
                              b'"com.termux:termux-am-library:v2.0.0"')
            raw = raw.replace(b"'net.lyu323:termux-am-library:v2.0.0'",
                              b"'com.termux:termux-am-library:v2.0.0'")
            if raw != o:
                open(p, "wb").write(raw)
    # AM_FIX: termux-am-library 是外部依赖，其 Java 包名 com.termux.am 不能改
    for dp, dn, fn in os.walk(OUT):
        for name in fn:
            p = os.path.join(dp, name)
            if os.path.splitext(name)[1].lower() not in {".java", ".kt", ".gradle", ".xml"}:
                continue
            try:
                raw = open(p, "rb").read()
            except OSError:
                continue
            o = raw
            raw = raw.replace(b"net.lyu323.am", b"com.termux.am")
            if raw != o:
                open(p, "wb").write(raw)
    log("文本文件替换：%d 个文件（Maven 坐标与外部库包名已还原）" % f)


def relocate_java_dirs():
    """把 src/.../com/termux/ 目录树搬到 src/.../net/lyu323/"""
    moved = 0
    for dp, dn, fn in os.walk(OUT, topdown=False):
        rel = os.path.relpath(dp, OUT).replace(os.sep, "/")
        if "/com/termux" not in rel:
            continue
        src = dp
        dst = dp.replace(os.sep + "com" + os.sep + "termux",
                         os.sep + "net" + os.sep + "lyu323")
        if src == dst:
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.isdir(dst):
            for name in os.listdir(src):
                shutil.move(os.path.join(src, name), os.path.join(dst, name))
            try:
                os.rmdir(src)
            except OSError:
                pass
        else:
            shutil.move(src, dst)
        moved += 1
    # 清理空掉的 com 目录
    for dp, dn, fn in os.walk(OUT, topdown=False):
        if os.path.basename(dp) == "com" and not os.listdir(dp):
            try:
                os.rmdir(dp)
            except OSError:
                pass
    log("目录迁移：%d 处" % moved)


def patch_build_gradle():
    p = os.path.join(OUT, "app", "build.gradle")
    s = open(p, encoding="utf-8").read()

    s = s.replace("versionCode 118", "versionCode 1")
    if 'applicationId "net.lyu323"' not in s:
        # AGP 8 要求 applicationId 在 defaultConfig{} 内，不能放 android{} 顶层
        s = s.replace('defaultConfig {', 'defaultConfig {\n        applicationId "net.lyu323"', 1)
    s = s.replace('versionName "0.118.0"', 'versionName "1.0.0"')
    s = s.replace('manifestPlaceholders.TERMUX_APP_NAME = "Termux"',
                  'manifestPlaceholders.TERMUX_APP_NAME = "极光终端"')

    # 固定签名：不用上游公开 testkey，避免和官方/其他构建签名不一致
    s = re.sub(r"storeFile file\('[^']*'\)",
               "storeFile file('../signing/aurora.jks')", s)
    s = re.sub(r"keyAlias '[^']*'", "keyAlias 'aurora'", s)
    s = re.sub(r"storePassword '[^']*'", "storePassword 'aurora2026'", s)
    s = re.sub(r"keyPassword '[^']*'", "keyPassword 'aurora2026'", s)
    if "signingConfigs" not in s:
        s = s.replace("android {", """android {
    signingConfigs {
        debug {
            storeFile file('../signing/aurora.jks')
            keyAlias 'aurora'
            storePassword 'aurora2026'
            keyPassword 'aurora2026'
        }
    }""", 1)

    # bootstrap 由 CI 脚本下载 + 等长改写后放进 app/src/main/cpp/
    s = s.replace("task downloadBootstraps() {",
                  "task downloadBootstraps() {\n    return // 由 scripts/prepare_bootstrap.py 生成改写版 bootstrap", 1)
    # 关掉 R8，避免派生后首次构建踩 proguard 规则
    s = s.replace("minifyEnabled true", "minifyEnabled false")
    open(p, "w", encoding="utf-8").write(s)
    log("app/build.gradle 已改：version 1.0.0 / 固定签名 / 跳过 bootstrap 下载")


def patch_manifest():
    p = os.path.join(OUT, "app", "src", "main", "AndroidManifest.xml")
    s = open(p, encoding="utf-8").read()

    # 去掉 sharedUserId：不再和任何官方插件共享 UID，从根上避开「签名集」冲突
    s = s.replace('    android:sharedUserId="${TERMUX_PACKAGE_NAME}"\n', "")
    s = s.replace('    android:sharedUserLabel="@string/shared_user_label">', "    >")
    s = s.replace('    android:sharedUserLabel="@string/shared_user_label">\n', "    >\n")
    s = re.sub(r'android:sharedUserLabel="@string/shared_user_label"', "", s)

    # 移除旧 launcher filter（只删含 android.intent.category.LAUNCHER 的那一个）
    def _drop(m):
        block = m.group(0)
        if 'android.intent.category.LAUNCHER"' in block and "LEANBACK_LAUNCHER" not in block:
            return ""
        return block

    s = re.sub(r"\s*<intent-filter>[\s\S]*?</intent-filter>", _drop, s, count=1)

    # 删掉上游 .HomeActivity alias（IOT_LAUNCHER 入口）
    s = re.sub(r'\s*<activity-alias\s+android:name="\.HomeActivity"[\s\S]*?</activity-alias>', "", s)

    launcher = """
        <activity
            android:name=".app.AuroraHomeActivity"
            android:exported="true"
            android:label="@string/application_name"
            android:theme="@style/Theme.Aurora">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
"""
    s = s.replace('tools:targetApi="m">', 'tools:targetApi="m">' + launcher, 1)
    open(p, "w", encoding="utf-8").write(s)

    # 主题
    tp = os.path.join(OUT, "app", "src", "main", "res", "values", "themes.xml")
    t = open(tp, encoding="utf-8").read()
    theme = """
    <style name="Theme.Aurora" parent="android:Theme.Material.NoActionBar">
        <item name="android:windowBackground">#FF070D18</item>
        <item name="android:statusBarColor">#FF070D18</item>
        <item name="android:navigationBarColor">#FF070D18</item>
    </style>
"""
    if 'name="Theme.Aurora"' not in t:
        t = t.replace("</resources>", theme + "</resources>")
    open(tp, "w", encoding="utf-8").write(t)

    # App 显示名
    sp = os.path.join(OUT, "app", "src", "main", "res", "values", "strings.xml")
    st = open(sp, encoding="utf-8").read()
    st = re.sub(r'(<string name="application_name">)[^<]*(</string>)',
                r"\g<1>极光终端\g<2>", st)
    open(sp, "w", encoding="utf-8").write(st)
    log("Manifest 已改：新 launcher / 去掉 sharedUserId / Aurora 主题")


def install_payload():
    mapping = [
        ("AuroraHomeActivity.java", "app/src/main/java/net/lyu323/app/AuroraHomeActivity.java"),
        ("AuroraUi.java", "app/src/main/java/net/lyu323/app/AuroraUi.java"),
        ("QuickShell.java", "app/src/main/java/net/lyu323/app/QuickShell.java"),
        ("prepare_bootstrap.py", "scripts/prepare_bootstrap.py"),
        ("rewrite_bootstrap.py", "scripts/rewrite_bootstrap.py"),
        ("build.yml", ".github/workflows/build.yml"),
        ("README.md", "README.md"),
        ("NOTICE.md", "NOTICE.md"),
    ]
    for src, dst in mapping:
        s = os.path.join(PAYLOAD, src)
        d = os.path.join(OUT, dst)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copyfile(s, d)
    # 派生脚本本体也进仓库，方便复现
    shutil.copyfile(os.path.join(ROOT, "tools", "fork.py"),
                    os.path.join(OUT, "scripts", "fork_from_upstream.py"))
    log("已装入 %d 个新增文件" % (len(mapping) + 1))


AGP8_DSL = True

def patch_sdk_dsl():
    """AGP 8.13 + Gradle 9 不接受 xxxSdkVersion(...) 方法形式，统一改成属性赋值。"""
    import re
    mods = ['app', 'terminal-emulator', 'terminal-view', 'termux-shared']
    for m in mods:
        p = os.path.join(OUT, m, 'build.gradle')
        s = open(p, encoding='utf-8').read()
        s = re.sub(r'compileSdkVersion\s+([^\n]+)', r'compileSdk = \1', s)
        s = re.sub(r'minSdkVersion\s+([^\n]+)', r'minSdk = \1', s)
        s = re.sub(r'targetSdkVersion\s+([^\n]+)', r'targetSdk = \1', s)
        s = re.sub(r'applicationId\s+"([^"]+)"', r'applicationId = "\1"', s)
        open(p, 'w', encoding='utf-8').write(s)
    log("4 个模块 SDK DSL 已切到 AGP8 属性写法")


def verify():
    bad = []
    skip = ("README.md", "NOTICE.md")
    for dp, dn, fn in os.walk(OUT):
        for name in fn:
            p = os.path.join(dp, name)
            rel = os.path.relpath(p, OUT).replace(os.sep, "/")
            # 文档/脚本里会故意引用旧包名作说明，不参与「残留」判定
            if rel in skip or rel.startswith(("scripts/", ".github/")):
                continue
            if os.path.splitext(name)[1].lower() not in TEXT_EXT:
                continue
            try:
                raw = open(p, "rb").read()
            except OSError:
                continue
            if OLD in raw or OLD_UNDER in raw:
                bad.append(rel)
    # 目录里也不能再有 com/termux
    for dp, dn, fn in os.walk(OUT):
        if os.sep + "com" + os.sep + "termux" in dp:
            bad.append("DIR " + os.path.relpath(dp, OUT))
    if bad:
        print("[fork] 残留旧包名：", bad[:20])
        sys.exit("派生不完整")
    p = os.path.join(OUT, "app", "build.gradle")
    s = open(p, encoding="utf-8").read()
    assert 'applicationId "net.lyu323"' in s
    assert 'namespace "net.lyu323"' in s
    assert os.path.isfile(os.path.join(OUT, "app/src/main/java/net/lyu323/app/AuroraHomeActivity.java"))
    log("校验通过：0 处旧包名残留")


if __name__ == "__main__":
    prepare()
    replace_text()
    relocate_java_dirs()
    patch_build_gradle()
    patch_manifest()
    install_payload()
    patch_sdk_dsl()
    verify()
    log("完成 ->", OUT)
