# -*- coding: utf-8 -*-
"""把 Downloads 里三份邮件补交作业并入作业目录。"""
import shutil, zipfile
from pathlib import Path

DL = Path.home() / "Downloads"
ROOT = Path("/Users/k1ssme/program/THU_AI_EDA/作业下载/课程大作业")
ITEMS = [
    ("2025316185_贾欣媛", "贾欣媛+2025316185+AI EDA课程大作业.zip"),
    ("2026210992_张嘉琪", "大作业完整工程与验证记录-张嘉琪-2026210992.zip"),
    ("2026210947_李俞波", "AI_EDA_实验报告.zip"),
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
    s = DL / src
    assert s.is_file(), s
    d = ROOT / folder; d.mkdir(parents=True, exist_ok=True)
    dst = d / src
    shutil.copy2(s, dst)
    assert dst.stat().st_size == s.stat().st_size
    n = extract(dst, d)
    print(f"{folder}: copied {s.stat().st_size/1e6:.1f}MB, extracted {n} files", flush=True)
