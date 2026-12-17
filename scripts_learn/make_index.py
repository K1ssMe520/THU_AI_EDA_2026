# -*- coding: utf-8 -*-
"""重建 README.md 与 _manifest.csv。"""
import csv
from pathlib import Path

ROOT = Path("/Users/k1ssme/program/THU_AI_EDA/作业下载/课程大作业")
EXT = {'.zip','.rar','.pdf','.docx','.xlsx','.pptx','.7z','.gz','.tgz','.doc'}
EMAIL = {
    "2025316185": ("2026-11-13", "邮件补交"),
    "2026210992": ("2026-11-13", "邮件补交"),
    "2026210947": ("2026-11-14", "邮件补交"),
    "2025316193": ("", "补交(桌面)"),
    "2026310891": ("", "补交(桌面)"),
}
old = {}
for r in csv.DictReader(open(ROOT / "_manifest.csv", encoding="utf-8-sig")):
    old[r["学号"]] = r["上交时间"]

rows = []
for d in sorted(p for p in ROOT.iterdir() if p.is_dir()):
    sid, name = d.name.split("_", 1)
    files = [p for p in d.rglob("*") if p.is_file() and not p.name.startswith("._")]
    mb = sum(p.stat().st_size for p in files) / 1e6
    arcs = [p.name for p in d.iterdir() if p.is_file() and p.suffix.lower() in EXT]
    t, src = EMAIL.get(sid, (old.get(sid, ""), "网络学堂"))
    rows.append([sid, name, t, src, len(files), round(mb, 1), arcs[0] if arcs else ""])

rows.sort(key=lambda r: r[0])
tot = sum(r[5] for r in rows) / 1000
lines = ["学号,姓名,上交时间,来源,文件数,解压后大小MB,提交原始包"]
lines += [",".join(str(x) for x in r) for r in rows]
(ROOT / "_manifest.csv").write_text("\n".join(lines), encoding="utf-8-sig")

undone = []
tbl = ["| # | 学号 | 姓名 | 上交时间 | 来源 | 文件数 | 解压后 | 原始提交包 |",
       "|---:|---|---|---|---|---:|---:|---|"]
for i, r in enumerate(rows, 1):
    tbl.append(f"| {i} | {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} MB | {r[6]} |")

doc = f"""# 课程大作业 学生提交汇总

- 课程：人工智能赋能的数字集成电路设计（80260391-0）
- 作业：课程大作业（实验要求、代码与报告提交要求）
- 截止时间：2026-11-12 23:59
- 已交：**{len(rows)}** 人（网络学堂 {sum(1 for r in rows if r[3]=="网络学堂")} + 邮件补交 {sum(1 for r in rows if r[3]=="邮件补交")} + 桌面补交 {sum(1 for r in rows if r[3].startswith("补交"))}） ｜ 未交：**{len(undone)}** 人
- 目录命名：`学号_姓名`，内含该同学提交的原始文件 + 解压后的完整内容
- 合计占用：约 {tot:.1f} GB

## 未提交（{len(undone)} 人）

""" + "\n".join(f"- {s} {n}" for s, n in undone) + """

## 已提交明细

""" + "\n".join(tbl) + """

## 说明

- `_manifest.csv` 为机器可读清单（同上表），`来源` 列区分「网络学堂」与「邮件补交」。
- 邮件补交 3 人：贾欣媛（11-13）、张嘉琪（11-13）、李俞波（11-14，网络学堂系统转发的补交邮件）。
- 提交物类型：压缩包（zip/rar/tar.gz）、Word 报告（.docx）、PDF 报告。
- 压缩包内 Windows 中文文件名（GBK）已自动转码，不会出现乱码。
- 原始提交文件保留在每个同学目录下，便于核对；解压内容与之一致。
"""
(ROOT / "README.md").write_text(doc, encoding="utf-8")
print(f"students={len(rows)} total={tot:.1f}GB")
for r in rows:
    if r[3] == "邮件补交": print(r)
