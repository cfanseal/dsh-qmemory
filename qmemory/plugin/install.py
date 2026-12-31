# -*- coding: utf-8 -*-
r"""把 dsh-plugin-qMemory 装进一个 DSH profile。

用法：
    python qmemory\plugin\install.py                 # 默认 profile=$DSH_PROFILE，缺省 desktop
    python qmemory\plugin\install.py --profile desktop
    python qmemory\plugin\install.py --list
    python qmemory\plugin\install.py --dry
    python qmemory\plugin\install.py --disable      # 关掉（cordis.patch.yml disabled:true）
    python qmemory\plugin\install.py --enable
    python qmemory\plugin\install.py --uninstall

装完要重启 DSH 宿主（脚本走文件拷贝，插件不热重载）。
若用 DSH 插件页的 Add plugin 安装（link），重新启用该行即可触发 profile 重组。
"""
import argparse
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))          # .../qMemory/qmemory/plugin
PROJECT = os.path.dirname(os.path.dirname(HERE))           # .../qMemory（项目根，含 .qmemory）
NAME = "dsh-plugin-qMemory"
QID = "qmemory"
PY = sys.executable
MARK = "# qMemory 插件开关（plugin/install.py --disable / --enable 写）"


def dsh_home():
    env = os.environ.get("DSH_HOME")
    if env:
        return env
    new = os.path.join(os.path.expanduser("~"), ".dsh")
    old = os.path.join(os.path.expanduser("~"), ".robowork", "dsh-home")
    # QM-66：先看新目录有没有 profiles；没有则兼容旧安装目录。
    if os.path.isdir(os.path.join(new, "profiles")):
        return new
    if os.path.isdir(os.path.join(old, "profiles")):
        return old
    return new


def default_profile():
    """环境里有 DSH_PROFILE 就用它；否则用桌面版最常见的 desktop。"""
    return os.environ.get("DSH_PROFILE") or "desktop"


def profiles_dir():
    return os.path.join(dsh_home(), "profiles")


def list_profiles():
    d = profiles_dir()
    if not os.path.isdir(d):
        return []
    return sorted(x for x in os.listdir(d) if os.path.isdir(os.path.join(d, x)))


def patch_yaml(folder):
    """把 cordis.patch.yml 的 root / python 改成本机实际路径。"""
    p = os.path.join(folder, "cordis.patch.yml")
    s = open(p, encoding="utf-8").read()
    out = []
    for line in s.splitlines():
        st = line.strip()
        if st.startswith("root:"):
            line = "        root: '%s'" % PROJECT.replace("\\", "/")
        elif st.startswith("python:"):
            line = "        python: '%s'" % PY.replace("\\", "/")
        out.append(line)
    open(p, "w", encoding="utf-8").write("\n".join(out) + "\n")


def install(profile, dry=False):
    base = os.path.join(profiles_dir(), profile)
    if not os.path.isdir(base):
        print("❌ profile 不存在：%s（先看 --list）" % base)
        return 1
    pj = os.path.join(base, "package.json")
    d = json.load(open(pj, encoding="utf-8")) if os.path.exists(pj) else {}
    deps = d.get("dependencies") or {}
    deps[NAME] = "file:" + HERE.replace("\\", "/")
    d["dependencies"] = deps
    prof = (d.get("dsh") or {}).get("profile") or {}
    b = list(prof.get("bundles") or [])
    if NAME not in b:
        b.append(NAME)
    prof["bundles"] = b
    d.setdefault("dsh", {})["profile"] = prof

    nm = os.path.join(base, "node_modules")
    dst = os.path.join(nm, NAME)
    print("[%s] profile = %s" % (profile, base))
    print("  package.json 依赖 → %s = file:%s" % (NAME, HERE))
    print("  拷包 → %s" % dst)
    if dry:
        print("  (dry：没写)")
        return 0
    json.dump(d, open(pj, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    os.makedirs(nm, exist_ok=True)
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(HERE, dst)
    patch_yaml(dst)
    print("  ✅ 已装。**重启 DSH 宿主** 后看 .qmemory\\qmemory_plugin.log 是否出现 plugin-loaded v…")
    return 0


def _strip_block(s):
    out, lines, i = [], s.splitlines(keepends=True), 0
    while i < len(lines):
        st = lines[i].strip()
        if st == MARK or st == "- id: %s" % QID:
            if st == MARK:
                i += 1
                continue
            i += 1
            while i < len(lines) and (lines[i].startswith("  ") or not lines[i].strip()):
                i += 1
            continue
        out.append(lines[i])
        i += 1
    return "".join(out).rstrip("\n") + "\n"


def set_disabled(profile, on=True):
    p = os.path.join(profiles_dir(), profile, "cordis.patch.yml")
    s = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    s2 = _strip_block(s)
    if on:
        if s2 and not s2.endswith("\n"):
            s2 += "\n"
        s2 += "\n%s\n- id: %s\n  disabled: true\n" % (MARK, QID)
    open(p, "w", encoding="utf-8").write(s2)
    print("[%s] %s → %s" % (profile, "已禁用 (disabled: true)" if on else "已启用", p))
    print("  **重启 DSH 宿主** 生效。")
    return 0


def uninstall(profile):
    base = os.path.join(profiles_dir(), profile)
    pj = os.path.join(base, "package.json")
    if os.path.exists(pj):
        d = json.load(open(pj, encoding="utf-8"))
        (d.get("dependencies") or {}).pop(NAME, None)
        prof = (d.get("dsh") or {}).get("profile") or {}
        if isinstance(prof.get("bundles"), list):
            prof["bundles"] = [x for x in prof["bundles"] if x != NAME]
        json.dump(d, open(pj, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    dst = os.path.join(base, "node_modules", NAME)
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    p = os.path.join(base, "cordis.patch.yml")
    if os.path.exists(p):
        # QM-01：先读后写（open(p, "w") 会先截断文件，再读就是空串 —— 别把别人的条目清掉）
        s = open(p, encoding="utf-8").read()
        open(p, "w", encoding="utf-8").write(_strip_block(s))
    print("[%s] 已卸载 dsh-plugin-qMemory。重启 DSH 宿主 生效。" % profile)
    return 0


def main():
    ap = argparse.ArgumentParser(description="安装 / 关闭 / 卸载 dsh-plugin-qMemory")
    ap.add_argument("--profile", default=default_profile())
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--disable", action="store_true")
    ap.add_argument("--enable", action="store_true")
    ap.add_argument("--uninstall", action="store_true")
    a = ap.parse_args()
    if a.list:
        print("profiles:", ", ".join(list_profiles()) or "（无）")
        return 0
    if a.disable:
        return set_disabled(a.profile, True)
    if a.enable:
        return set_disabled(a.profile, False)
    if a.uninstall:
        return uninstall(a.profile)
    return install(a.profile, dry=a.dry)


if __name__ == "__main__":
    sys.exit(main())
