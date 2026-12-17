# -*- coding: utf-8 -*-
"""把每份提交中的报告类文件抽取成纯文本，便于统一阅读与打分。"""
import re, subprocess
from pathlib import Path
from docx import Document
from pypdf import PdfReader

ROOT = Path("/Users/k1ssme/program/THU_AI_EDA/作业下载/课程大作业")
OUT = Path("/Users/k1ssme/program/THU_AI_EDA/grading/corpus")
OUT.mkdir(parents=True, exist_ok=True)
PER_FILE_CAP = 60000

def docx_text(p):
    d = Document(p)
    parts = [par.text for par in d.paragraphs]
    for t in d.tables:
        for row in t.rows:
            cells = [c.text.strip().replace("\n", " ") for c in row.cells]
            parts.append(" | ".join(cells))
    return "\n".join(x for x in parts if x.strip())

def pdf_text(p):
    r = PdfReader(str(p))
    return "\n".join((pg.extract_text() or "") for pg in r.pages[:80])

def any_text(p):
    suf = p.suffix.lower()
    if suf == ".docx":
        try: return docx_text(p)
        except Exception: pass
    if suf == ".pdf":
        try: return pdf_text(p)
        except Exception: pass
    if suf in (".md", ".txt", ".markdown"):
        try: return p.read_text(encoding="utf-8", errors="ignore")
        except Exception: return ""
    if suf == ".doc":
        try:
            return subprocess.run(["textutil", "-convert", "txt", "-stdout", str(p)],
                                  capture_output=True, timeout=60).stdout.decode("utf-8", "ignore")
        except Exception: return ""
    return ""

REPORT_HINT = re.compile(r"(报告|report|提交说明|README|复现|总结|说明)", re.I)

for folder in sorted(p for p in ROOT.iterdir() if p.is_dir()):
    sid, name = folder.name.split("_", 1)
    cands = []
    for f in folder.rglob("*"):
        if not f.is_file() or f.stat().st_size > 20_000_000: continue
        if f.suffix.lower() not in (".docx", ".pdf", ".md", ".txt", ".doc"): continue
        rel = str(f.relative_to(folder))
        depth = rel.count("/")
        if depth > 5: continue
        if any(k in rel for k in ("环境准备", "teaching.md", "作业提交要求与报告模板", "requirements", "LICENSE")):
            continue
        score = 0
        if REPORT_HINT.search(f.name): score += 3
        if f.suffix.lower() in (".docx", ".pdf"): score += 2
        score -= depth
        cands.append((score, len(rel), f))
    cands.sort(key=lambda x: (-x[0], x[1]))
    picked, total = [], 0
    for _, _, f in cands[:6]:
        t = any_text(f)
        t = t.strip()
        if len(t) < 80: continue
        picked.append((str(f.relative_to(folder)), t[:PER_FILE_CAP]))
        total += len(t)
        if total > 220000: break
    body = []
    for rel, t in picked:
        body.append(f"\n\n########## 文件: {rel} ##########\n{t}")
    txt = f"学生: {sid} {name}\n" + "\n".join(body)
    (OUT / f"{sid}_{name}.txt").write_text(txt, encoding="utf-8")
    print(f"{sid}_{name}: {len(picked)} files, {len(txt)} chars -> {[p[0] for p in picked]}", flush=True)
