# -*- coding: utf-8 -*-
"""用正确的编码规则重新解压所有 zip（修复 Windows GBK 文件名乱码）。"""
import json, re, shutil, sys, zipfile
from pathlib import Path

ROOT = Path("/Users/k1ssme/program/THU_AI_EDA/作业下载/课程大作业")

def dec(info):
    name = info.filename
    if info.flag_bits & 0x800:
        return name
    try:
        b = name.encode("cp437")
    except UnicodeEncodeError:
        return name
    for enc in ("utf-8", "gbk", "gb18030"):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            continue
    return name

def extract(zf: Path, dest: Path):
    with zipfile.ZipFile(zf) as z:
        items = []
        for info in z.infolist():
            nm = dec(info).replace("\\", "/").strip("/")
            if not nm or nm.startswith("__MACOSX"):
                continue
            items.append((nm, info.is_dir() or nm.endswith("/"), info))
        for nm, isdir, _ in items:
            if isdir:
                (dest / nm).mkdir(parents=True, exist_ok=True)
        n = 0
        for nm, isdir, info in items:
            if isdir:
                continue
            t = dest / nm
            if t.exists() and t.is_dir():
                t = t.with_name(t.name + "_file")
            t.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as s, open(t, "wb") as d:
                shutil.copyfileobj(s, d)
            n += 1
        return n

def main():
    done = 0
    for folder in sorted(p for p in ROOT.iterdir() if p.is_dir()):
        arcs = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".zip"]
        if len(arcs) != 1:
            continue
        arc = arcs[0]
        for o in [p for p in folder.iterdir() if p.name != arc.name]:
            shutil.rmtree(o) if o.is_dir() else o.unlink()
        try:
            n = extract(arc, folder)
            print(f"{folder.name}: {n} files  ({arc.name})", flush=True)
            done += 1
        except Exception as e:
            print(f"{folder.name}: FAIL {e}", flush=True)
    print("re-extracted", done)

main()
