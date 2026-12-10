import asyncio, sys, os, glob, shutil
from playwright.async_api import async_playwright
R=sys.argv[1]; OUT=sys.argv[2]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--use-gl=swiftshader","--enable-webgl","--ignore-gpu-blocklist"])
        # 1) Studio judge tour
        ctx=await b.new_context(viewport={"width":1280,"height":720},record_video_dir=f"{OUT}/tour",record_video_size={"width":1280,"height":720})
        pg=await ctx.new_page()
        await pg.goto(f"file://{R}/bess_studio.html#tour")
        await pg.wait_for_timeout(2500+8*15000+4000)
        await ctx.close()
        # 2) 3D Lab mission
        ctx=await b.new_context(viewport={"width":1280,"height":720},record_video_dir=f"{OUT}/lab",record_video_size={"width":1280,"height":720})
        pg=await ctx.new_page()
        await pg.goto(f"file://{R}/bess_lab.html"); await pg.wait_for_timeout(5000)
        await pg.click("#runbtn"); await pg.wait_for_timeout(24000)
        await pg.click("#b-explode"); await pg.wait_for_timeout(5000)
        await ctx.close()
        await b.close()
asyncio.run(main())
