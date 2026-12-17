# -*- coding: utf-8 -*-
"""批量下载课程作业：按 学号_姓名 建文件夹，保存原始压缩包并解压。"""
import re, sys, time, json, shutil, zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

HOME = Path("/Users/k1ssme/program/THU_AI_EDA")
PROFILE = HOME / ".browser-profile2"
URL = "https://learn.tsinghua.edu.cn/f/wlxt/kczy/xszy/teacher/beforePageList?zyid=26ef84e8a13dda7b01a17c2948f47756&wlkcid=2026-2027-1152229508"
ASSIGN = "课程大作业"                # 作业名称（用于总文件夹）
ROOT = HOME / "作业下载" / ASSIGN
BASE = "https://learn.tsinghua.edu.cn"

def safe(name: str) -> str:
    return re.sub(r'[/\\:*?"<>|]', "_", name).strip()

def parse_rows(html: str):
    s = BeautifulSoup(html, "html.parser")
    out = []
    for r in s.select("#done tbody tr"):
        tds = r.find_all("td")
        if len(tds) < 9:
            continue
        sid = tds[2].get_text(strip=True)
        name = tds[3].get_text(strip=True)
        a = r.select_one("td:nth-of-type(9) a[href]")
        if a and a.get("href", "").startswith("/"):
            out.append((sid, name, a["href"], tds[9].get_text(strip=True) if len(tds) > 9 else ""))
    return out

def decode_cd(cd: str) -> str:
    m = re.search(r'filename="?([^";]+)"?', cd or "")
    if not m:
        return ""
    raw = m.group(1).strip()
    try:
        return raw.encode("latin-1").decode("utf-8")
    except Exception:
        return raw

def extract(zf: Path, dest: Path):
    with zipfile.ZipFile(zf) as z:
        for info in z.infolist():
            nm = info.filename.replace("\\", "/").strip("/")
            if not nm or nm.startswith("__MACOSX"):
                continue
            target = (dest / nm).resolve()
            if not str(target).startswith(str(dest.resolve())):
                continue
            if info.is_dir() or nm.endswith("/"):
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, open(target, "wb") as fh:
                shutil.copyfileobj(src, fh)

def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(str(PROFILE), channel="chrome", headless=True)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(URL, timeout=90000)
        page.wait_for_selector("#done tbody tr", timeout=60000)
        rows = parse_rows(page.content())
        title_el = page.query_selector(".zy-title") or page.query_selector("h1, .title")
        print(f"共 {len(rows)} 份已交作业", flush=True)

        manifest = []
        for i, (sid, name, href, tsub) in enumerate(rows, 1):
            folder = ROOT / safe(f"{sid}_{name}")
            folder.mkdir(parents=True, exist_ok=True)
            fn = ""
            ok = False
            for attempt in range(3):
                try:
                    r = ctx.request.get(BASE + href, timeout=120000)
                    if r.status != 200:
                        print(f"[{i}/{len(rows)}] {sid} {name} HTTP {r.status} retry", flush=True)
                        time.sleep(2); continue
                    data = r.body()
                    fn = decode_cd(r.headers.get("content-disposition", ""))
                    if not fn or not fn.lower().endswith(".zip"):
                        fn = f"{sid}_{name}.zip"
                    fn = safe(fn)
                    zpath = folder / fn
                    zpath.write_bytes(data)
                    try:
                        extract(zpath, folder)
                        ex = "ok"
                    except Exception as e:
                        ex = f"extract_fail:{e}"
                    manifest.append({"学号": sid, "姓名": name, "上交时间": tsub,
                                     "文件": fn, "字节": len(data), "解压": ex})
                    print(f"[{i}/{len(rows)}] {sid} {name} -> {fn} ({len(data)/1e6:.1f}MB) {ex}", flush=True)
                    ok = True
                    break
                except Exception as e:
                    print(f"[{i}/{len(rows)}] {sid} {name} err {e} retry", flush=True)
                    time.sleep(2)
            if not ok:
                manifest.append({"学号": sid, "姓名": name, "上交时间": tsub, "文件": "", "字节": 0, "解压": "download_fail"})

        (ROOT / "_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        lines = ["学号,姓名,上交时间,文件,MB,解压"]
        for m in manifest:
            lines.append(f'{m["学号"]},{m["姓名"]},{m["上交时间"]},{m["文件"]},{m["字节"]/1e6:.1f},{m["解压"]}')
        (ROOT / "_manifest.csv").write_text("\n".join(lines), encoding="utf-8-sig")
        print("DONE", flush=True)
        ctx.close()

if __name__ == "__main__":
    main()
