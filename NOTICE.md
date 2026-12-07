# NOTICE · 版权与许可证声明

## 本作品

**极光终端 / AuroraTermux v1.0.0**
修改日期：2026-12-07
基于 `termux/termux-app` 的修改版本，整体以 **GNU General Public License v3.0 only (GPL-3.0-only)** 授权。
完整许可证全文见 `LICENSE.md`。

本 App 的「关于」页按 GPLv3 要求展示了交互式法律声明。

## 上游与第三方

| 组件 | 来源 | 许可证 |
| --- | --- | --- |
| termux-app 主程序 | https://github.com/termux/termux-app | GPL-3.0-only |
| terminal-emulator / terminal-view | 源自 jackpal/Android-Terminal-Emulator | Apache-2.0 |
| termux-shared | termux-app 仓库内子模块 | 见 `termux-shared/LICENSE.md`（文件头 SPDX 标注） |
| AndroidX / Material / Guava / Markwon | Maven 依赖 | 各自许可证 |

上游版权声明、各子模块 LICENSE 文件均**逐字保留**，未删除、未改写。

## 本派生版本做了哪些修改

1. 包名由 `com.termux` 改为 `net.lyu323`（等长），连带 Java 包名、namespace、applicationId、Manifest 占位符、provider authorities、RUN_COMMAND 权限与 action、JNI 函数名全部同步替换。
2. 新增 `AuroraHomeActivity` / `AuroraUi` / `QuickShell` 三个图形化类，Manifest 的 LAUNCHER 指向新主页；新增 `Theme.Aurora` 主题。
3. 移除 `android:sharedUserId` 与上游 `.HomeActivity` alias；移除原 LAUNCHER intent-filter。
4. `app/build.gradle`：版本改为 1.0.0/1，签名改指向 `signing/aurora.jks`，跳过 `downloadBootstraps` 任务，关闭 R8。
5. 新增 `scripts/prepare_bootstrap.py` / `scripts/rewrite_bootstrap.py`：对官方 bootstrap zip 做等长字节替换，输出到 `app/src/main/cpp/`。
6. 新增 `.github/workflows/build.yml` 自动构建；新增本 NOTICE、中文 README 与 `scripts/fork_from_upstream.py`。
7. 官方 bootstrap 二进制**不在本仓库分发**：CI 构建时从 termux/termux-packages 官方 Release 下载后即时改写。

## 声明

本项目与 Termux 官方项目无隶属关系，未使用其商标、签名密钥或应用商店条目。
不构成法律意见；如有授权疑问请以上游仓库内 LICENSE 文件为准。
