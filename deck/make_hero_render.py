#!/usr/bin/env python3
"""Hero render of R-B at its simulated 40 degC peak, for the cover.

Same 3D Lab model and the same per-cell temperatures (per-cell network scaled to the twin's
average and hottest cell), rendered for print:
  - transparent background, no floor, no grid, no cast shadows
  - enclosure hidden so every cell is visible
  - 2x pixel ratio
  - colour scale stretched over the cells' own range (written to hero_scale.json and
    drawn as a legend on the slide), instead of the Lab's fixed ambient..60 degC scale

    python3 deck/make_hero_render.py   ->  deck/renders_light/H1_hero_heat.png + hero_scale.json
"""
import asyncio, base64, io, json, math, os
from playwright.async_api import async_playwright
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "renders_light")
LAB = os.path.join(ROOT, "docs", "lab.html")
SWAPS = [
    ("scene.fog = new T.Fog(0x070C14, 700, 1600);", "scene.fog = null;"),
    ("floor.receiveShadow = true; scene.add(floor);", "floor.receiveShadow = true; floor.visible = false; scene.add(floor);"),
    ("grid.material.opacity = .45; scene.add(grid);", "grid.material.opacity = .45; grid.visible = false; scene.add(grid);"),
    ("let DPR = WEAK ? 1 : Math.min(window.devicePixelRatio || 1, 1.25);", "let DPR = 2;"),
    ("renderer.shadowMap.enabled = !WEAK;", "renderer.shadowMap.enabled = false;"),
    ("function perf(ms) {", "function perf(ms) { return;"),
    ("sh.renderOrder = -1; root.add(sh); }", "sh.renderOrder = -1; sh.visible = false; root.add(sh); }"),
    ("const lo = S.amb, hi = 60;", "const lo = (window.__LO ?? S.amb), hi = (window.__HI ?? 60);"),
    ("const root = new T.Group(); scene.add(root);", "const root = new T.Group(); scene.add(root); window.__root = root;"),
    ("const Tk = f.tc + (nf.T[c.k] - mean) * sc, u = (Tk - lo) / (hi - lo);",
     "const Tk = f.tc + (nf.T[c.k] - mean) * sc, u = (Tk - lo) / (hi - lo); (window.__TK = window.__TK || {})[c.k] = Tk;"),
]
HIDE = """header,aside,.toolbar,#legend,#caption,#hint,.hud,.chbar,.chwrap,#loading,.nowebgl,.tourcard,.toast{display:none!important}
main,.app{display:block!important;height:100vh!important}.stage{display:block!important;height:100vh!important;width:100vw!important}
#gl{width:100vw!important;height:100vh!important}body{overflow:hidden}"""


async def main():
    os.makedirs(OUT, exist_ok=True)
    html = open(LAB, encoding="utf8").read()
    for a, b in SWAPS:
        assert html.count(a) == 1, a
        html = html.replace(a, b)
    async with async_playwright() as p:
        br = await p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        pg = await br.new_page(viewport={"width": 1800, "height": 1200}, device_scale_factor=1)
        await pg.route("**/lab_hero.html", lambda r: r.fulfill(body=html, content_type="text/html"))
        await pg.goto("file://" + os.path.join(ROOT, "docs", "lab_hero.html"))
        await pg.wait_for_timeout(10000)
        await pg.evaluate("() => __lab.play(false)")
        await pg.add_style_tag(content=HIDE)
        await pg.evaluate("""() => { const st = document.querySelector('.stage'); [...st.children].forEach(e => { if (e.id !== 'gl') e.style.display = 'none'; });
                                     dispatchEvent(new Event('resize')); }""")
        await pg.wait_for_timeout(1500)
        for bid, on in (("b-heat", True), ("b-flow", False), ("b-xray", False), ("b-explode", False), ("b-labels", False)):
            cur = await pg.get_attribute("#" + bid, "aria-pressed")
            if (cur == "true") != on:
                await pg.evaluate(f"() => document.getElementById('{bid}').click()")
        peak = await pg.evaluate("() => { const F = __lab.state.frames; let b = F[0]; F.forEach(f => { if (f.th > b.th) b = f; }); return b.t; }")
        await pg.evaluate(f"() => __lab.setFrame({peak})"); await pg.wait_for_timeout(800)
        tk = await pg.evaluate("() => Object.values(window.__TK || {})")
        assert tk, "per-cell temperatures not captured"
        lo, hi = math.floor(min(tk) * 2) / 2, math.ceil(max(tk) * 2) / 2
        if hi - lo < 1.0: lo = hi - 1.0
        await pg.evaluate(f"() => {{ window.__LO = {lo}; window.__HI = {hi}; __lab.setFrame({peak}); }}")
        # hide the glass enclosure so every cell shows
        await pg.evaluate("""() => window.__root.traverse(o => { const p = o.userData && o.userData.part; if (p && p.kind === 'enclosure') o.visible = false; })""")
        await pg.evaluate("() => __lab.scene().goView('iso')"); await pg.wait_for_timeout(3000)
        await pg.mouse.move(900, 600)
        for _ in range(2):                                   # step back a little so pipes and leads fit
            await pg.mouse.wheel(0, 120); await pg.wait_for_timeout(150)
        await pg.wait_for_timeout(2000)
        data = await pg.evaluate("() => __lab.scene().screenshot()")
        im = Image.open(io.BytesIO(base64.b64decode(data.split(",", 1)[1]))).convert("RGBA")
        bb = im.split()[3].point(lambda v: 255 if v > 8 else 0).getbbox()
        pad = int(0.03 * max(bb[2] - bb[0], bb[3] - bb[1]))
        im = im.crop((max(0, bb[0] - pad), max(0, bb[1] - pad), min(im.width, bb[2] + pad), min(im.height, bb[3] + pad)))
        im.save(os.path.join(OUT, "H1_hero_heat.png"))
        info = dict(frame_s=peak, cell_min=round(min(tk), 2), cell_max=round(max(tk), 2), scale_lo=lo, scale_hi=hi, n_cells=len(tk))
        json.dump(info, open(os.path.join(OUT, "hero_scale.json"), "w"), indent=1)
        print("wrote H1_hero_heat.png", im.size, info)
        await br.close()

asyncio.run(main())
