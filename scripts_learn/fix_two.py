# -*- coding: utf-8 -*-
import shutil, zipfile
from pathlib import Path
ROOT = Path("/Users/k1ssme/program/THU_AI_EDA/作业下载/课程大作业")

def dec(info):
    name = info.filename
    if info.flag_bits & 0x800: return name
    try: b = name.encode("cp437")
    except UnicodeEncodeError: return name
    for enc in ("utf-8","gbk","gb18030"):
        try: return b.decode(enc)
        except UnicodeDecodeError: continue
    return name

def extract(zf, dest):
    with zipfile.ZipFile(zf) as z:
        items=[]
        for info in z.infolist():
            raw = dec(info).replace("\\","/")
            isdir = info.is_dir() or raw.endswith("/")
            nm = raw.strip("/")
            if not nm or nm.startswith("__MACOSX"): continue
            items.append((nm,isdir,info))
        for nm,isdir,_ in items:
            if isdir: (dest/nm).mkdir(parents=True,exist_ok=True)
        n=0
        for nm,isdir,info in items:
            if isdir: continue
            t=dest/nm
            if t.exists() and t.is_dir(): t=t.with_name(t.name+"_file")
            t.parent.mkdir(parents=True,exist_ok=True)
            with z.open(info) as s, open(t,"wb") as d: shutil.copyfileobj(s,d)
            n+=1
        return n

for name in ["2022011182_陈建楠","2026210932_徐安翱"]:
    folder = ROOT/name
    arcs=[p for p in folder.iterdir() if p.is_file() and p.suffix.lower()==".zip"]
    arc=arcs[0]
    for o in [p for p in folder.iterdir() if p.name!=arc.name]:
        shutil.rmtree(o) if o.is_dir() else o.unlink()
    try: print(name, extract(arc,folder), "files")
    except Exception as e: print(name,"FAIL",e)
