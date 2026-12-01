import json, os
from playwright.sync_api import sync_playwright
OUT=r"D:\Quarter04\home-builder-app\M11_FINAL_VERIFICATION_EVIDENCE"
CHROME=r"C:\Users\dell\AppData\Local\ms-playwright\chromium-1208\chrome-win64\chrome.exe"
target="https://naksha-ai.vercel.app"
res={"target":target,"steps":[]}
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=CHROME, headless=True)
    ctx=browser.new_context(viewport={"width":1280,"height":800})
    page=ctx.new_page()
    page.goto(target, wait_until="networkidle", timeout=30000); page.wait_for_timeout(1500)
    title=page.title(); body=page.inner_text('body')[:500]
    res["title"]=title; res["body_snippet"]=body
    page.screenshot(path=os.path.join(OUT,"deployed_1280_landing2.png"), full_page=True)
    # click start designing
    for name in ["Start Designing","Launch Studio","Get Started"]:
        try:
            b=page.get_by_role("button", name=name)
            if b.count()>0 and b.first.is_visible():
                b.first.click(timeout=2000); page.wait_for_timeout(1500); res["studio_click"]=name; break
        except Exception: pass
    page.screenshot(path=os.path.join(OUT,"deployed_1280_after_start.png"), full_page=True)
    # auth modal?
    res["has_email"]=page.locator('input[type="email"], input[name="email"]').count()>0
    # mobile
    ctx.close()
    ctx=browser.new_context(viewport={"width":375,"height":812})
    page=ctx.new_page(); page.goto(target, wait_until="networkidle", timeout=30000); page.wait_for_timeout(1200)
    page.screenshot(path=os.path.join(OUT,"deployed_375_landing2.png"), full_page=True)
    ctx.close(); browser.close()
with open(os.path.join(OUT,"deployed_check2.json"),"w",encoding="utf-8") as f: json.dump(res,f,indent=2)
print("ok")
