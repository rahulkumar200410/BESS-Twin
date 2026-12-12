#!/usr/bin/env python3
"""Transparent-background renders of the R-B module from the 3D Lab, for light slides.

Same model and camera as make_renders.py, but the Lab's dark floor, grid and fog are
switched off while rendering, so the PNGs carry an alpha channel and sit cleanly on
white slides (no black frame).

    python3 deck/make_renders_light.py     writes deck/renders_light/*.png
"""
import asyncio, base64, io, os
from playwright.async_api import async_playwright
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "renders_light")
LAB = os.path.join(ROOT, "docs", "lab.html")
SWAPS = [("scene.fog = new T.Fog(0x070C14, 700, 1600);", "scene.fog = null;"),
         ("floor.receiveShadow = true; scene.add(floor);", "floor.receiveShadow = true; floor.visible = false; scene.add(floor);"),
         ("grid.material.opacity = .45; scene.add(grid);", "grid.material.opacity = .45; grid.visible = false; scene.add(grid);")]
HIDE = """header,aside,.toolbar,#legend,#caption,#hint,.hud,.chbar,.chwrap,#loading,.nowebgl,.tourcard,.toast{display:none!important}
main,.app{display:block!important;height:100vh!important}.stage{display:block!important;height:100vh!important;width:100vw!important}
#gl{width:100vw!important;height:100vh!important}body{overflow:hidden}"""


async def main():
    os.makedirs(OUT, exist_ok=True)
    html = open(LAB, encoding="utf8").read()
    for a, b in SWAPS:
        assert a in html, a
        html = html.replace(a, b)
    async with async_playwright() as p:
        br = await p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        pg = await br.new_page(viewport={"width": 2400, "height": 1500}, device_scale_factor=1)
        await pg.route("**/lab_light.html", lambda r: r.fulfill(body=html, content_type="text/html"))
        await pg.goto("file://" + os.path.join(ROOT, "docs", "lab_light.html"))
        await pg.wait_for_timeout(9000)
        await pg.evaluate("() => __lab.play(false)")
        await pg.add_style_tag(content=HIDE)
        await pg.evaluate("""() => { const st = document.querySelector('.stage'); [...st.children].forEach(e => { if (e.id !== 'gl') e.style.display = 'none'; });
                                     dispatchEvent(new Event('resize')); }""")
        await pg.wait_for_timeout(1500)

        async def press(id_, on):
            cur = await pg.get_attribute("#" + id_, "aria-pressed")
            if (cur == "true") != on:
                await pg.evaluate(f"() => document.getElementById('{id_}').click()")

        async def shot(name, view="iso", heat=False, flow=False, xray=False, explode=False, t=None, wait=2500):
            await press("b-heat", heat); await press("b-flow", flow); await press("b-xray", xray)
            await press("b-explode", explode); await press("b-labels", False)
            if t is not None:
                await pg.evaluate(f"() => __lab.setFrame({t})")
            await pg.evaluate(f"() => __lab.scene().goView('{view}')"); await pg.wait_for_timeout(wait)
            data = await pg.evaluate("() => __lab.scene().screenshot()")
            im = Image.open(io.BytesIO(base64.b64decode(data.split(",", 1)[1]))).convert("RGBA")
            a = im.split()[3].point(lambda v: 255 if v > 24 else 0)
            bb = a.getbbox()
            pad = int(0.04 * max(bb[2] - bb[0], bb[3] - bb[1]))
            bb = (max(0, bb[0] - pad), max(0, bb[1] - pad), min(im.width, bb[2] + pad), min(im.height, bb[3] + pad))
            im = im.crop(bb)
            im.thumbnail((1400, 1400), Image.LANCZOS)
            im.save(os.path.join(OUT, name + ".png")); print("wrote", name, im.size)

        peak = await pg.evaluate("() => { const F = __lab.state.frames; let b = F[0]; F.forEach(f => { if (f.th > b.th) b = f; }); return b.t; }")
        await shot("L1_module_iso")
        await shot("L2_module_exploded", explode=True, wait=4500)
        await shot("L3_module_xray", xray=True)
        await shot("L4_heat_at_peak_40C", heat=True, t=peak)
        await shot("L5_heat_and_coolant_flow", heat=True, flow=True, t=peak)
        await br.close()

asyncio.run(main())
