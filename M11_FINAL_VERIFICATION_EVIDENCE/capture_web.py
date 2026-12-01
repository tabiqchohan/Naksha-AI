import json, os, time
from playwright.sync_api import sync_playwright

OUT = r"D:\Quarter04\home-builder-app\M11_FINAL_VERIFICATION_EVIDENCE"
URL = "http://127.0.0.1:4173"
CHROME = r"C:\Users\dell\AppData\Local\ms-playwright\chromium-1208\chrome-win64\chrome.exe"
viewports = [(375,812,"375"),(768,1024,"768"),(1280,800,"1280")]
results = []

def snap(page, name):
    path = os.path.join(OUT, name)
    page.screenshot(path=path, full_page=True)
    return path

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME, headless=True)
    for w,h,label in viewports:
        context = browser.new_context(viewport={"width":w,"height":h})
        page = context.new_page()
        console = []
        page_errors = []
        page.on("console", lambda msg: console.append(f"{msg.type}:{msg.text}"))
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        entry = {"viewport": label, "steps": [], "console_errors": [], "page_errors": []}
        try:
            page.goto(URL, wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(1500)
            snap(page, f"web_{label}_landing.png")
            entry["steps"].append({"step":"landing","status":"captured"})
            # check horizontal overflow
            overflow = page.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 2")
            entry["horizontal_overflow"] = bool(overflow)
            # try open auth
            for text in ["Sign In","Get Started","Sign in","Start Designing"]:
                try:
                    loc = page.get_by_role("button", name=text)
                    if loc.count()>0 and loc.first.is_visible():
                        loc.first.click(timeout=2000)
                        page.wait_for_timeout(800)
                        snap(page, f"web_{label}_auth.png")
                        entry["steps"].append({"step":"auth_modal","status":"captured","trigger":text})
                        break
                except Exception as e:
                    pass
            # close modal if open
            try:
                page.keyboard.press("Escape")
                page.wait_for_timeout(300)
            except: pass
            # try navigate into studio: look for Start Designing / Launch Studio
            for text in ["Start Designing","Launch Studio","Open Studio","Enter Studio"]:
                try:
                    loc = page.get_by_role("button", name=text)
                    if loc.count()>0 and loc.first.is_visible():
                        loc.first.click(timeout=2000)
                        page.wait_for_timeout(1500)
                        snap(page, f"web_{label}_studio.png")
                        entry["steps"].append({"step":"studio","status":"captured","trigger":text})
                        break
                except Exception: pass
            # try click sidebar buttons
            for name in ["BOQ","Compliance","Projects","Buy Credits","Profile","Exports","3D","2D"]:
                try:
                    loc = page.get_by_text(name, exact=False)
                    if loc.count()>0:
                        loc.first.click(timeout=1500)
                        page.wait_for_timeout(800)
                        snap(page, f"web_{label}_{name.lower().replace(' ','_')}.png")
                        entry["steps"].append({"step":name,"status":"captured"})
                except Exception as e:
                    entry["steps"].append({"step":name,"status":"not_captured","error":str(e)[:200]})
        except Exception as e:
            entry["fatal"] = str(e)
        entry["console_errors"] = [c for c in console if c.startswith("error")][:30]
        entry["page_errors"] = page_errors[:30]
        results.append(entry)
        context.close()
    browser.close()

with open(os.path.join(OUT,"web_capture.json"),"w",encoding="utf-8") as f:
    json.dump(results,f,indent=2)
print("done")
