#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CI 辅助：把构建日志发布到 ci-logs 分支。

GitHub 的 job logs / artifact 下载域名在部分网络环境被策略挡住，
但 raw.githubusercontent.com 可读，所以把日志当作仓库文件写到一个
不触发 workflow 的分支，便于从 raw 地址取回。
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.request

REPO = os.environ.get("GITHUB_REPOSITORY", "lyu323/aurora-termux")
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
API = "https://api.github.com"


def req(method, path, data=None):
    url = API + path
    body = json.dumps(data).encode() if data is not None else None
    r = urllib.request.Request(url, data=body, method=method)
    r.add_header("Authorization", "Bearer " + TOKEN)
    r.add_header("Accept", "application/vnd.github+json")
    r.add_header("User-Agent", "aurora-termux-ci")
    if body:
        r.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def main():
    src, branch, dest = sys.argv[1], sys.argv[2], sys.argv[3]
    raw = open(src, "rb").read()
    # 日志只留最近 60KB，避免超 API 限制
    if len(raw) > 60000:
        raw = b"...(truncated)...\n" + raw[-60000:]

    status, ref = req("GET", "/repos/%s/git/ref/heads/main" % REPO)
    if status != 200:
        print("取 main sha 失败", status, ref)
        return
    sha = ref["object"]["sha"]

    req("POST", "/repos/%s/git/refs" % REPO,
        {"ref": "refs/heads/" + branch, "sha": sha})  # 422 = 分支已存在，忽略

    old = None
    st, cur = req("GET", "/repos/%s/contents/%s?ref=%s" % (REPO, dest, branch))
    if st == 200:
        old = cur.get("sha")

    payload = {
        "message": "CI 发布 %s" % dest,
        "content": base64.b64encode(raw).decode(),
        "branch": branch,
    }
    if old:
        payload["sha"] = old
    st, out = req("PUT", "/repos/%s/contents/%s" % (REPO, dest), payload)
    print("发布 %s -> %s/%s : HTTP %s" % (src, branch, dest, st))
    if st not in (200, 201):
        print(out)
        sys.exit(1)


if __name__ == "__main__":
    main()
