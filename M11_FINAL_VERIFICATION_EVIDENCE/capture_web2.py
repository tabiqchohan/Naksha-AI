import json, os
from playwright.sync_api import sync_playwright
OUT=r"D:\Quarter04\home-builder-app\M11_FINAL_VERIFICATION_EVIDENCE"
URL="http://127.0.0.1:4173"
CHROME=r"C:\Users\dell\AppData\Local\ms-playwright\chromium-1208\chrome-win64\chrome.exe"
viewports=[(375,812,"375"),(768,1024,"768"),(1280,800,"1280")]
results=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=CHROME, headless=True)
    for w,h,label in viewports:
        context=browser.new_context(viewport={"width":w,"height":h})
        page=context.new_page()
        errs=[]; page.on("pageerror", lambda e: errs.append(str(e)))
        r={"viewport":label,"shots":[],"overflow":None,"errors":[]}
        page.goto(URL, wait_until="networkidle", timeout=30000); page.wait_for_timeout(1200)
        # landing full
        r["overflow"]=page.evaluate("()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+2")
        page.screenshot(path=os.path.join(OUT,f"web_{label}_landing_full.png"), full_page=True); r["shots"].append("landing_full")
        # click Start Designing or Launch Studio
        clicked=False
        for name in ["Start Designing","Launch Studio","Open Studio","Enter Studio","Design Now","Get Started"]:
            try:
                btn=page.get_by_role("button", name=name)
                if btn.count()>0 and btn.first.is_visible():
                    btn.first.click(timeout=2000); page.wait_for_timeout(1500); clicked=True; r["studio_trigger"]=name; break
            except Exception: pass
        if not clicked:
            # try link/text
            for name in ["Start Designing","Launch Studio"]:
                try:
                    loc=page.get_by_text(name, exact=False)
                    if loc.count()>0 and loc.first.is_visible():
                        loc.first.click(timeout=2000); page.wait_for_timeout(1500); clicked=True; r["studio_trigger"]=name; break
                except Exception: pass
        page.screenshot(path=os.path.join(OUT,f"web_{label}_after_start.png"), full_page=True); r["shots"].append("after_start")
        # if auth modal appeared, capture it; we cannot login without real creds - record
        # check for studio elements
        has_canvas = page.locator('canvas').count()>0
        has_3d = page.get_by_text('3D', exact=False).count()>0
        r["has_canvas"]=has_canvas; r["has_3d_text"]=has_3d
        # try to click nav items visible
        for name in ["BOQ / Cost","Compliance","Export","Projects","Settings","Profile","Buy Credits","Credits"]:
            try:
                loc=page.get_by_text(name, exact=False)
                if loc.count()>0 and loc.first.is_visible():
                    loc.first.click(timeout=1500); page.wait_for_timeout(800)
                    page.screenshot(path=os.path.join(OUT,f"web_{label}_{name.lower().replace(' ','_').replace('/','_')}.png"), full_page=True)
                    r["shots"].append(name)
            except Exception as e:
                r.setdefault("click_errors",[]).append({name:str(e)[:150]})
        r["errors"]=errs[:20]
        results.append(r)
        context.close()
    browser.close()
with open(os.path.join(OUT,"web_capture2.json"),"w",encoding="utf-8") as f: json.dump(results,f,indent=2)
print("done")
