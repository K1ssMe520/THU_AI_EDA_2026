# -*- coding: utf-8 -*-
"""打开受控 Chrome 等待登录，登录成功后进入“课程邮件”并保存列表页 HTML。"""
import pathlib, time
from playwright.sync_api import sync_playwright

BASE = pathlib.Path(__file__).resolve().parent.parent
PROFILE = BASE / ".browser-profile"
OUT = BASE / "scripts_learn" / "dump"
OUT.mkdir(parents=True, exist_ok=True)
HOME_URL = "https://learn.tsinghua.edu.cn/f/wlxt/index/course/teacher/course?wlkcid=2026-2027-1152229508"
MAIL_URL = "https://learn.tsinghua.edu.cn/f/wlxt/mail/yj_yjxxb/teacher/beforePageList?wlkcid=2026-2027-1152229508"

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        str(PROFILE), channel="chrome", headless=False,
        viewport={"width": 1500, "height": 950},
        args=["--no-first-run", "--no-default-browser-check"],
    )
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto("https://learn.tsinghua.edu.cn/f/login", timeout=60000)
    print("WAITING_FOR_LOGIN", flush=True)

    deadline = time.time() + 15 * 60
    ok = False
    while time.time() < deadline:
        try:
            if "/f/login" not in page.url and "learn.tsinghua.edu.cn" in page.url:
                ok = True
                break
        except Exception:
            pass
        time.sleep(1.5)

    print("LOGIN_OK" if ok else "LOGIN_TIMEOUT", flush=True)
    if ok:
        page.goto(MAIL_URL, timeout=90000)
        page.wait_for_timeout(4000)
        (OUT / "mail.html").write_text(page.content(), encoding="utf-8")
        page.screenshot(path=str(OUT / "mail.png"), full_page=True)
        print("MAIL_SAVED", page.url, flush=True)
        # 保持窗口打开，便于后续交互
        while True:
            time.sleep(5)
