# -*- coding: utf-8 -*-
"""打开受控 Chrome，等待用户手动登录网络学堂，然后保存作业列表页 HTML。"""
import sys, time, pathlib
from playwright.sync_api import sync_playwright

URL = "https://learn.tsinghua.edu.cn/f/wlxt/kczy/xszy/teacher/beforePageList?zyid=26ef84e8a13dda7b01a17c2948f47756&wlkcid=2026-2027-1152229508"
BASE = pathlib.Path(__file__).resolve().parent.parent
PROFILE = BASE / ".browser-profile"
OUT = BASE / "scripts_learn" / "dump"
OUT.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        str(PROFILE), channel="chrome", headless=False,
        viewport={"width": 1500, "height": 950},
        args=["--no-first-run", "--no-default-browser-check"],
    )
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(URL, timeout=60000)
    print("OPENED:", page.url, flush=True)

    deadline = time.time() + 20 * 60
    ok = False
    while time.time() < deadline:
        try:
            u = page.url
            if "/f/login" not in u:
                txt = page.inner_text("body")[:200000]
                if ("学号" in txt or "姓名" in txt) and len(txt) > 500:
                    ok = True
                    break
        except Exception:
            pass
        time.sleep(1.5)

    print("LOGIN_OK" if ok else "LOGIN_TIMEOUT", flush=True)
    if ok:
        page.wait_for_timeout(2500)
        (OUT / "list.html").write_text(page.content(), encoding="utf-8")
        frames = []
        for f in page.frames:
            frames.append(f.url)
            try:
                (OUT / ("frame_%d.html" % len(frames))).write_text(f.content(), encoding="utf-8")
            except Exception:
                pass
        (OUT / "frames.txt").write_text("\n".join(frames), encoding="utf-8")
        page.screenshot(path=str(OUT / "page.png"), full_page=True)
        print("SAVED to", OUT, flush=True)
    ctx.close()
