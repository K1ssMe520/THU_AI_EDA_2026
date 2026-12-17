# -*- coding: utf-8 -*-
"""补齐下载 + 修正扩展名 + 重新解压。"""
import json, re, shutil, subprocess, sys, time, zipfile
from pathlib import Path
from bs4 import BeautifulSoup
import requests

HOME = Path("/Users/k1ssme/program/THU_AI_EDA")
ROOT = HOME / "作业下载" / "课程大作业"
BASE = "https://learn.tsinghua.edu.cn"
MAGIC = {b"PK\x03\x04": ".zip", b"Rar!": ".rar", b"%PDF": ".pdf", b"7z\xbc\xaf": ".7z"}

def safe(n): return re.sub(r'[/\\:*?"<>|]', "_", n).strip()

def rows():
    s = BeautifulSoup((HOME / "scripts_learn/dump/list.html").read_text(encoding="utf-8"), "html.parser")
    out = []
    for r in s.select("#done tbody tr"):
        tds = r.find_all("td")
        a = r.select_one("td:nth-of-type(9) a[href]")
        if len(tds) >= 10 and a:
            out.append((tds[2].get_text(strip=True), tds[3].get_text(strip=True), a["href"], tds[9].get_text(strip=True)))
    return out

def session():
    ck = {c["name"]: c["value"] for c in json.load(open("/tmp/learn_cookies.json"))
          if c["domain"].endswith("learn.tsinghua.edu.cn")}
    s = requests.Session(); s.cookies.update(ck)
    s.headers["User-Agent"] = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36"
    return s

def cd_name(r):
    cd = r.headers.get("content-disposition", "")
    m = re.search(r'filename="?([^";]+)"?', cd)
    if not m: return ""
    raw = m.group(1).strip()
    try: return raw.encode("latin-1").decode("utf-8")
    except Exception: return raw

def fix_ext(f: Path):
    magic = f.read_bytes()[:4]
    for k, ext in MAGIC.items():
        if magic.startswith(k):
            if f.suffix.lower() != ext:
                nf = f.with_suffix(ext)
                if nf.exists(): nf.unlink()
                f.rename(nf)
                return nf
            return f
    return f

def extract(zf: Path, dest: Path):
    with zipfile.ZipFile(zf) as z:
        entries = []
        for info in z.infolist():
            nm = info.filename.replace("\\", "/")
            isdir = info.is_dir() or info.filename.endswith(("/", "\\"))
            nm = nm.strip("/")
            if not nm or nm.startswith("__MACOSX"): continue
            entries.append((nm, isdir, info))
        for nm, isdir, _ in entries:
            if isdir: (dest / nm).mkdir(parents=True, exist_ok=True)
        for nm, isdir, info in entries:
            if isdir: continue
            target = dest / nm
            if target.exists() and target.is_dir():
                target = target.with_name(target.name + "_file")
            if target.parent.exists() and not target.parent.is_dir():
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, open(target, "wb") as fh:
                shutil.copyfileobj(src, fh)

def rar_extract(f: Path, dest: Path):
    for cmd in (["bsdtar", "-xf", str(f), "-C", str(dest)], ["unar", "-o", str(dest), str(f)]):
        try:
            r = subprocess.run(cmd, capture_output=True, timeout=600)
            if r.returncode == 0: return True
        except Exception: pass
    return False

def main():
    rs = rows()
    print("rows:", len(rs), flush=True)
    s = session()
    manifest = []
    for i, (sid, name, href, tsub) in enumerate(rs, 1):
        folder = ROOT / safe(f"{sid}_{name}"); folder.mkdir(parents=True, exist_ok=True)
        # 1) 下载缺失
        arcs = [p for p in folder.iterdir() if p.is_file()]
        if not arcs:
            for attempt in range(4):
                try:
                    r = s.get(BASE + href, timeout=180, stream=True)
                    if r.status_code != 200:
                        print(f"  !! {sid} HTTP {r.status_code}", flush=True); time.sleep(3); continue
                    fn = safe(cd_name(r)) or f"{sid}_{name}.zip"
                    if not re.search(r"\.(zip|rar|7z|pdf|tar|gz)$", fn, re.I): fn += ".zip"
                    p = folder / fn
                    with open(p, "wb") as fh:
                        for chunk in r.iter_content(1 << 20):
                            fh.write(chunk)
                    print(f"[{i}/48] {sid} {name} downloaded {fn} {p.stat().st_size/1e6:.1f}MB", flush=True)
                    break
                except Exception as e:
                    print(f"  !! {sid} {e}", flush=True); time.sleep(3)
        # 2) 修正扩展名
        files = [p for p in folder.iterdir() if p.is_file() and not p.name.startswith("._")]
        if len(files) == 1:
            files = [fix_ext(files[0])]
        # 3) 需要解压？
        arc = files[0] if len(files) == 1 else None
        status = "ok"
        if arc:
            others = [p for p in folder.iterdir() if p.name != arc.name]
            if len(others) <= 1:   # 只有压缩包/或上次解压残缺
                for o in others:
                    if o.is_dir(): shutil.rmtree(o)
                    else: o.unlink()
                try:
                    if arc.suffix.lower() == ".zip":
                        extract(arc, folder); status = "extracted"
                    elif arc.suffix.lower() in (".rar", ".7z"):
                        status = "extracted" if rar_extract(arc, folder) else "extract_fail"
                    else:
                        status = "single_file"
                except Exception as e:
                    status = f"extract_fail:{e}"
        else:
            status = "multi_file" if files else "missing"
        print(f"[{i}/48] {sid} {name} {status} ({len(list(folder.iterdir()))} items)", flush=True)
        manifest.append({"学号": sid, "姓名": name, "上交时间": tsub,
                         "归档文件": arc.name if arc else "", "大小MB": round(arc.stat().st_size/1e6, 1) if arc else 0,
                         "处理": status})
    (ROOT / "_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["学号,姓名,上交时间,归档文件,大小MB,处理"]
    lines += [f'{m["学号"]},{m["姓名"]},{m["上交时间"]},{m["归档文件"]},{m["大小MB"]},{m["处理"]}' for m in manifest]
    (ROOT / "_manifest.csv").write_text("\n".join(lines), encoding="utf-8-sig")
    print("ALL DONE", flush=True)

if __name__ == "__main__":
    main()
