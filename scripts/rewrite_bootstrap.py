#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把官方 bootstrap-<arch>.zip 改写成本项目包名可用版本。

原理：官方包里的 ELF、shebang、dpkg 数据库、symlink 目标都硬编码了
    /data/data/com.termux/files/usr
而新包名 net.lyu323 与 com.termux 等长，因此可以逐条 zip 条目做
**等长字节替换**，字符串长度/偏移/ELF 段布局全都不变，无需重编译
termux-packages（那需要 Docker + NDK + 数小时）。

用法：python3 rewrite_bootstrap.py 官方.zip 改写后.zip
"""
import sys
import zipfile

OLD = b"com.termux"
NEW = b"net.lyu323"
OLD_UNDER = b"com_termux"
NEW_UNDER = b"net_lyu323"
assert len(OLD) == len(NEW) and len(OLD_UNDER) == len(NEW_UNDER)


def rewrite(src, dst):
    zin = zipfile.ZipFile(src, "r")
    zout = zipfile.ZipFile(dst, "w", allowZip64=True)
    total = 0
    touched = 0
    for item in zin.infolist():
        data = zin.read(item.filename)
        n = data.count(OLD) + data.count(OLD_UNDER)
        if n:
            data = data.replace(OLD, NEW).replace(OLD_UNDER, NEW_UNDER)
            total += n
            touched += 1
        name = item.filename.replace("com.termux", "net.lyu323") \
                            .replace("com_termux", "net_lyu323")
        zi = zipfile.ZipInfo(name, item.date_time)
        zi.compress_type = item.compress_type
        zi.external_attr = item.external_attr
        zi.internal_attr = item.internal_attr
        zi.create_system = item.create_system
        zi.comment = item.comment
        zi.extra = item.extra
        zout.writestr(zi, data)
    zout.close()
    zin.close()
    return total, touched


def verify(path):
    z = zipfile.ZipFile(path, "r")
    residual = 0
    newhits = 0
    for name in z.namelist():
        d = z.read(name)
        residual += d.count(OLD) + d.count(OLD_UNDER)
        newhits += d.count(NEW) + d.count(NEW_UNDER)
    bad = z.testzip()
    return residual, newhits, bad


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("用法: rewrite_bootstrap.py <官方.zip> <改写后.zip>")
    t, f = rewrite(sys.argv[1], sys.argv[2])
    r, h, bad = verify(sys.argv[2])
    print("替换命中 %d 处 / %d 个条目" % (t, f))
    print("残留旧包名 %d 处，新包名 %d 处，zip 损坏项 %s" % (r, h, bad))
    if r or not h or bad:
        sys.exit("改写校验失败")
    print("OK ->", sys.argv[2])
