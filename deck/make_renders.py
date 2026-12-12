#!/usr/bin/env python3
"""Clean high-resolution renders of the R-B module from the 3D Lab (our own model, no UI), for slides and reports.

    python3 deck/make_renders.py        writes deck/renders/*.png (3200 x 2000 px)
"""
import asyncio, os
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); OUT = os.path.join(HERE, "renders")
URL = "file://" + os.path.join(ROOT, "docs", "lab.html")
HIDE = """header,aside,.toolbar,#legend,#caption,#hint,.hud,.chbar,.chwrap,#loading,.nowebgl,.tourcard,.toast{display:none!important}
main,.app{display:block!important;height:100vh!important}.stage{display:block!important;height:100vh!important;width:100vw!important}
#gl{width:100vw!important;height:100vh!important}body{overflow:hidden}"""

async def main():
    os.makedirs(OUT, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        pg = await b.new_page(viewport={"width": 2400, "height": 1500}, device_scale_factor=1)
        await pg.goto(URL); await pg.wait_for_timeout(9000)
        await pg.evaluate("() => __lab.play(false)")
        await pg.add_style_tag(content=HIDE)
        # hide every overlay inside the stage except the 3D canvas
        await pg.evaluate("""() => { const st = document.querySelector('.stage'); [...st.children].forEach(e => { if (e.id !== 'gl') e.style.display = 'none'; });
                                     dispatchEvent(new Event('resize')); }""")
        await pg.wait_for_timeout(1500)
        async def press(id_, on):
            cur = await pg.get_attribute("#" + id_, "aria-pressed")
            if (cur == "true") != on: await pg.evaluate(f"() => document.getElementById('{id_}').click()")
        async def shot(name, view="iso", heat=False, flow=False, xray=False, explode=False, labels=False, t=None, wait=2500, zoom=0):
            await press("b-heat", heat); await press("b-flow", flow); await press("b-xray", xray); await press("b-explode", explode); await press("b-labels", labels)
            if t is not None: await pg.evaluate(f"() => __lab.setFrame({t})")
            await pg.evaluate(f"() => __lab.scene().goView('{view}')"); await pg.wait_for_timeout(wait)
            if zoom:
                await pg.mouse.move(1200, 750)
                for _ in range(zoom): await pg.mouse.wheel(0, -120); await pg.wait_for_timeout(120)
                await pg.wait_for_timeout(1500)
            data = await pg.evaluate("() => __lab.scene().screenshot()")
            import base64
            from PIL import Image, ImageOps
            import io
            im = Image.open(io.BytesIO(base64.b64decode(data.split(",", 1)[1]))).convert("RGB")
            g = im.convert("HSV").split()                       # crop to the module: bright or saturated pixels, plus a margin
            mask = Image.eval(g[2], lambda v: 255 if v > 95 else 0)
            bb = mask.getbbox() or (0, 0, im.width, im.height)
            pad = int(0.07 * max(bb[2] - bb[0], bb[3] - bb[1]))
            bb = (max(0, bb[0] - pad), max(0, bb[1] - pad), min(im.width, bb[2] + pad), min(im.height, bb[3] + pad))
            w, h = bb[2] - bb[0], bb[3] - bb[1]; cxm, cym = (bb[0] + bb[2]) // 2, (bb[1] + bb[3]) // 2
            if w / h < 1.6: w = min(im.width, int(h * 1.6))     # keep a 16:10 frame for slides when the picture allows it
            else: h = int(w / 1.6)
            bb = (max(0, cxm - w // 2), max(0, cym - h // 2), min(im.width, cxm + w // 2), min(im.height, cym + h // 2))
            im.crop(bb).save(os.path.join(OUT, name + ".png")); print("wrote", name, im.crop(bb).size)
        peak = await pg.evaluate("() => { const F = __lab.state.frames; let b = F[0]; F.forEach(f => { if (f.th > b.th) b = f; }); return b.t; }")
        await shot("R1_module_iso", heat=False)
        await shot("R2_module_exploded", heat=False, explode=True, labels=False, wait=4500, zoom=1)
        await shot("R3_module_xray", heat=False, xray=True)
        await shot("R4_heat_at_peak_40C", heat=True, t=peak)
        await shot("R5_heat_and_coolant_flow", heat=True, flow=True, t=peak)
        await shot("R6_top_view_heat", view="top", heat=True, t=peak)
        await shot("R7_front_view", view="front", heat=False)
        await b.close()

asyncio.run(main())
