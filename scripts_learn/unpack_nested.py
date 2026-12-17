# -*- coding: utf-8 -*-
"""把指定学生目录里嵌套的 zip/rar 解包到同名目录（不覆盖已有内容）。"""
import shutil, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path("/Users/k1ssme/program/THU_AI_EDA/作业下载/课程大作业")
TARGETS = sys.argv[1:]

def dec(info):
    n = info.filename
    if info.flag_bits & 0x800: return n
    try: b = n.encode("cp437")
    except UnicodeEncodeError: return n
    for enc in ("utf-8", "gbk", "gb18030"):
        try: return b.decode(enc)
        except UnicodeDecodeError: continue
    return n

def extract(zf, dest):
    with zipfile.ZipFile(zf) as z:
        items = []
        for i in z.infolist():
            raw = dec(i).replace("\\", "/")
            items.append((raw.strip("/"), i.is_dir() or raw.endswith("/"), i))
        for nm, isdir, _ in items:
            if nm and isdir: (dest / nm).mkdir(parents=True, exist_ok=True)
        n = 0
        for nm, isdir, i in items:
            if not nm or isdir or nm.startswith("__MACOSX"): continue
            t = dest / nm
            t.parent.mkdir(parents=True, exist_ok=True)
            with z.open(i) as s, open(t, "wb") as d: shutil.copyfileobj(s, d)
            n += 1
        return n

for name in TARGETS:
    folder = ROOT / name
    for arc in sorted(folder.rglob("*.zip")):
        dest = arc.with_suffix("")
        if dest.exists() and any(dest.iterdir()):
            continue
        # 跳过已解包的顶层包（同级已有解压目录）
        try:
            n = extract(arc, dest)
            print(f"{arc.relative_to(ROOT)} -> {dest.name} ({n} files)", flush=True)
        except Exception as e:
            print(f"FAIL {arc}: {e}", flush=True)
    for arc in sorted(folder.rglob("*.rar")):
        dest = arc.with_suffix("")
        if dest.exists() and any(dest.iterdir()):
            continue
        r = subprocess.run(["bsdtar", "-xf", str(arc), "-C", str(dest)], capture_output=True)
        print(f"{arc.relative_to(ROOT)} -> {dest.name} rar rc={r.returncode}", flush=True)
