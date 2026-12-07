# 极光终端 / AuroraTermux

基于 [termux/termux-app](https://github.com/termux/termux-app) 上游源码派生的**图形化终端 App**。
不是官方 Termux 的皮肤，是一个能独立安装、独立升级、和官方版同时存在的派生版本。

- 包名：`net.lyu323`（官方是 `com.termux`）
- 版本：`1.0.0` / versionCode `1`
- 许可证：**GPL-3.0-only**（继承上游，见 `LICENSE.md` 与 `NOTICE.md`）

## 为什么要新包名，以及那个「等长」的巧思

`com.termux` 和 `net.lyu323` **都是 10 个字符**。这不只是为了好记：

官方 bootstrap（预置的 bash / dpkg / apt 等二进制）里硬编码了

```
/data/data/com.termux/files/usr
```

改包名后，App 私有目录会变成 `/data/data/net.lyu323/files/usr`，而 Android 不允许应用访问别的包名的私有目录。常规做法是**用 Docker + NDK 重编译整套 termux-packages**（数小时、几十 GB）。

因为新旧包名等长，本项目改为对官方 bootstrap 的每个 zip 条目做**等长字节替换**：

```
com.termux  ->  net.lyu323      （长度不变）
com_termux  ->  net_lyu323      （JNI 函数名，长度不变）
```

ELF 的 `.interp` / `DT_RUNPATH`、脚本 shebang、dpkg 数据库、symlink 目标、Java 包名、Manifest 占位符、provider authorities、RUN_COMMAND 权限名，全部一次替换到位，字符串偏移与段布局不变。脚本在 `scripts/rewrite_bootstrap.py`，CI 里由 `scripts/prepare_bootstrap.py` 自动拉官方最新 bootstrap 并生成 4 个架构的版本。

## 关于「包名一样 + 签名不一样」的不兼容

这个组合确实会触发 `INSTALL_FAILED_UPDATE_INCOMPATIBLE`。本项目的处理是**从根上绕开，而不是让用户删东西**：

1. **包名不同** → 和官方 Termux 是两个 App，可以直接共存，不需要卸载官方版。
2. **签名固定** → `signing/aurora.jks` 随仓库固定，本仓库后续所有版本用同一张证书，能直接覆盖升级。
3. **去掉 `android:sharedUserId`** → 不再和官方插件共享 UID，从根上避免「签名集不同」的插件冲突。
4. **provider / 权限 / action 全部换成新前缀** → 不会误连到官方组件。

代价（如实说）：官方 Termux:API / Termux:Boot / Termux:Widget 等插件**不兼容**本版；外部 App 若要发命令，权限要改成 `net.lyu323.permission.RUN_COMMAND`，并在 `~/.termux/termux.properties` 里设 `allow-external-apps=true`。

## 图形化 UI

- Aurora 深色玻璃：渐变竖条分区、半透明卡片、薄荷描边、三级圆角
- 顶部 AppBar + 底部**悬浮胶囊玻璃 Dock**，4 个 Tab：首页 / 命令 / 扩展 / 关于
- 切页只切 `visibility`，不重建 View，输入和输出不会丢
- **Dock 只响应点按切页**：没有长按、没有水滴透镜、没有拖拽吸附
- 命令页的「系统 Shell」用 `/system/bin/sh` 真执行并显示输出；「复制到完整终端」把命令放进剪贴板并打开 TermuxActivity
- 关于页按 GPL 要求展示法律声明

## 构建

本地需要 Android SDK 36 / Build-Tools 36.0.0 / NDK 29.0.14206865 / JDK 17：

```bash
python3 scripts/prepare_bootstrap.py     # 下载并改写 bootstrap
./gradlew assembleDebug                  # 产出 app/build/outputs/apk/debug/*.apk
```

更省事的是推到 GitHub：`.github/workflows/build.yml` 会在 Actions 里自动装 SDK、改写 bootstrap、编译、用 `apksigner` 验签并上传 APK 构件；打 `v*` tag 时自动发 Release。

## 边界（不粉饰）

- **没做真机验证**。编译、bootstrap 改写、签名校验都能自动跑，但首次启动解压 bootstrap、ELF 里的等长替换是否 100% 覆盖所有硬编码路径，必须在真机上确认。
- `signing/aurora.jks` 为了「签名固定、可覆盖升级」提交在公开仓库里，**私钥是公开的**。它只保证同一仓库出的包互相兼容，不提供任何安全保证；正式分发请换成自己的 keystore 并保密，同时删掉仓库里这份。
- 官方插件不兼容；Docker / systemd / MySQL 这类重服务在 Android 上仍跑不了。
- 图形页的「系统 Shell」和完整终端是两个不同环境，前者没有 `pkg` / `python`。
- apt 源仍指向官方源，可用；包内的硬编码路径已改写为本 App 私有目录。
- 上游 `termux-app` 是 GPL-3.0-only；`terminal-emulator` / `terminal-view` 源自 Apache-2.0 的 Android Terminal Emulator；`termux-shared` 按其目录内 LICENSE 单独授权。详见 `NOTICE.md`。

## 复现派生过程

`scripts/fork_from_upstream.py` 记录了从上游 tarball 到本工程的全部改动（复制 → 文本替换 → 目录迁移 → 改 build.gradle / Manifest → 装入新增文件 → 校验 0 残留）。
