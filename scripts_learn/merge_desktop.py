# -*- coding: utf-8 -*-
"""把桌面两份补交作业并入作业目录。"""
import shutil, zipfile
from pathlib import Path

DESK = Path.home() / "Desktop"
ROOT = Path("/Users/k1ssme/program/THU_AI_EDA/作业下载/课程大作业")
ITEMS = [
    ("2025316193_吴宗桓", "THU_AI_EDA_2026(1).zip"),
    ("2026310891_许致远", "许致远_2026310891_AI_EDA_2026(1).zip"),
]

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
            if t.exists() and t.is_dir(): t = t.with_name(t.name + "_file")
            t.parent.mkdir(parents=True, exist_ok=True)
            with z.open(i) as s, open(t, "wb") as d: shutil.copyfileobj(s, d)
            n += 1
        return n

for folder, src in ITEMS:
    s = DESK / src
    assert s.is_file(), s
    d = ROOT / folder; d.mkdir(parents=True, exist_ok=True)
    dst = d / (folder.split("_", 1)[1] + "_" + src.replace("(1)", "").lstrip())
    dst = d / src.replace("(1)", "")
    shutil.copy2(s, dst)
    assert dst.stat().st_size == s.stat().st_size
    n = extract(dst, d)
    print(f"{folder}: {s.stat().st_size/1e6:.1f}MB -> {dst.name}, extracted {n} files", flush=True)
