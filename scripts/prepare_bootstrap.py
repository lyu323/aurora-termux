#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CI 前置步骤：拉官方最新 bootstrap，等长改写后放进 app/src/main/cpp/。

在 GitHub Actions runner 上执行（它能访问 release-assets.githubusercontent.com）。
本地若被网络策略挡住，可手动把官方 zip 放到 _cache/ 后重跑。
"""
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rewrite_bootstrap import rewrite, verify  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CPP = os.path.join(ROOT, "app", "src", "main", "cpp")
CACHE = os.path.join(ROOT, "_cache")
ARCHS = ["aarch64", "arm", "i686", "x86_64"]
API = "https://api.github.com/repos/termux/termux-packages/releases?per_page=8"


def latest_tag():
    req = urllib.request.Request(API, headers={
        "User-Agent": "aurora-termux-builder",
        "Accept": "application/vnd.github+json",
    })
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok:
        req.add_header("Authorization", "Bearer " + tok)
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    for rel in data:
        if rel.get("tag_name", "").startswith("bootstrap-") and "apt.android-7" in rel["tag_name"]:
            return rel["tag_name"], {a["name"]: a["browser_download_url"]
                                     for a in rel.get("assets", [])}
    raise RuntimeError("找不到 apt-android-7 bootstrap release")


def download(url, dst):
    req = urllib.request.Request(url, headers={"User-Agent": "aurora-termux-builder"})
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok:
        req.add_header("Authorization", "Bearer " + tok)
    with urllib.request.urlopen(req, timeout=300) as r, open(dst, "wb") as f:
        while True:
            chunk = r.read(1024 * 256)
            if not chunk:
                break
            f.write(chunk)
    if os.path.getsize(dst) < 10 * 1024 * 1024:
        raise RuntimeError("下载文件异常小：" + dst)


def main():
    os.makedirs(CPP, exist_ok=True)
    os.makedirs(CACHE, exist_ok=True)
    tag, assets = latest_tag()
    print("官方 bootstrap 版本:", tag)
    for arch in ARCHS:
        name = "bootstrap-%s.zip" % arch
        url = assets.get(name)
        if not url:
            raise RuntimeError("缺少资产 " + name)
        raw = os.path.join(CACHE, name)
        if not (os.path.isfile(raw) and os.path.getsize(raw) > 10 * 1024 * 1024):
            print("下载", name)
            download(url, raw)
        out = os.path.join(CPP, name)
        n, touched = rewrite(raw, out)
        r, h, bad = verify(out)
        print("  %-22s 替换 %5d 处 / %4d 条目 / 残留 %d / %.1f MB"
              % (name, n, touched, r, os.path.getsize(out) / 1048576.0))
        if r or not h or bad or n == 0:
            raise RuntimeError("改写校验失败：" + name)
    print("4 个架构 bootstrap 已就位 ->", CPP)


if __name__ == "__main__":
    main()
