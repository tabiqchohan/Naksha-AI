import json, os, re, urllib.request
from playwright.sync_api import sync_playwright
OUT=r"D:\Quarter04\home-builder-app\M11_FINAL_VERIFICATION_EVIDENCE"
CHROME=r"C:\Users\dell\AppData\Local\ms-playwright\chromium-1208\chrome-win64\chrome.exe"
# try likely deployed URLs
candidates=["https://naksha-ai.vercel.app","https://naksha-ai-git-main-tabiqchohans-projects.vercel.app","https://naksha-ai-tabiqchohan.vercel.app"]
reachable=[]
for u in candidates:
    try:
        r=urllib.request.urlopen(u, timeout=10)
        reachable.append({"url":u,"status":r.status})
    except Exception as e:
        reachable.append({"url":u,"error":str(e)[:200]})
with open(os.path.join(OUT,"deployed_probe.json"),"w",encoding="utf-8") as f: json.dump(reachable,f,indent=2)
# capture deployed root for reachable one
target=None
for r in reachable:
    if r.get("status")==200:
        target=r["url"]; break
res={"target":target,"reachable":reachable,"shots":[]}
if target:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=CHROME, headless=True)
        for w,h,label in [(375,812,"375"),(1280,800,"1280")]:
            ctx=browser.new_context(viewport={"width":w,"height":h})
            page=ctx.new_page()
            page.goto(target, wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(1500)
            path=os.path.join(OUT,f"deployed_{label}_landing.png")
            page.screenshot(path=path, full_page=True)
            res["shots"].append(path)
            ctx.close()
        browser.close()
with open(os.path.join(OUT,"deployed_check.json"),"w",encoding="utf-8") as f: json.dump(res,f,indent=2)
print(json.dumps({"target":target}))
