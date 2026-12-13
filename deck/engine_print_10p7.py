#!/usr/bin/env python3
"""The engine's print-out for the candidate designs at the 10.7 W/K cooling design basis (slide 7).

    python3 deck/engine_print_10p7.py          # prints the engine output (10.7 W/K)
    python3 deck/engine_print_10p7.py --png    # also redraws deck/figures/s7_engine_print.png from that output

Same engine, same calib.json, same configs/recommended.json as `python3 bess_platform.py --config ...`; the only change
is the plate conductance: P["cool_scale"] is scaled by 10.7 / 12.5 (FEM design basis instead of the twin's 12.5 W/K
optimistic default), the same scaling as at_G() in design_basis_study.py. --out and --tables go to a temporary folder,
so the committed results are never overwritten. Simulation only.
"""
import contextlib, io, os, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
import bess_platform as bp

G_DESIGN = 10.7

def engine_output():
    keep = dict(bp.P); argv = sys.argv
    try:
        bp.P["cool_scale"] = keep["cool_scale"] * G_DESIGN / bp.FEM_G_TWIN
        with tempfile.TemporaryDirectory() as td:
            sys.argv = ["bess_platform.py", "--config", "configs/recommended.json",
                        "--out", os.path.join(td, "r.json"), "--tables", os.path.join(td, "t.md")]
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                bp.main()
        return buf.getvalue()
    finally:
        sys.argv = argv; bp.P.clear(); bp.P.update(keep)

def draw(txt, path):
    from PIL import Image, ImageDraw, ImageFont
    lines = txt.splitlines()
    i0 = next(i for i, s in enumerate(lines) if s.startswith("design"))
    tab = lines[i0:i0 + 5]
    j0 = next(i for i, s in enumerate(lines) if s.startswith("R-B 4S5P low-loss:"))
    blk = [lines[j0]] + [s for s in lines[j0 + 1:j0 + 17] if s.startswith("  ")]
    W, H = 1945, 780; im = Image.new("RGB", (W, H), "#0f1629"); dr = ImageDraw.Draw(im)
    mono = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
    F = ImageFont.truetype(mono, 21); FB = ImageFont.truetype(mono.replace(".ttf", "-Bold.ttf"), 21)
    dr.rectangle([0, 0, W, 46], fill="#1c2540")
    for k, c in enumerate(("#ff5f57", "#febc2e", "#28c840")): dr.ellipse([18 + k * 28, 14, 36 + k * 28, 32], fill=c)
    dr.text((118, 12), "~/BESS-Twin — engine on the candidate designs (engine v3.2, bench-calibrated calib.json, 10.7 W/K design basis)", font=F, fill="#c9d1e4")
    y0 = 62; lh = 30
    dr.text((30, y0), "$ python3 deck/engine_print_10p7.py   # bess_platform.py --config configs/recommended.json at 10.7 W/K", font=FB, fill="#7cc4ff"); y0 += lh
    for s in tab:
        dr.text((30, y0), s[:150], font=F, fill="#ffd866" if s.startswith("R-B") else "#e6e9f2"); y0 += lh
    y0 += lh // 2
    for s in blk:
        if s.startswith("R-B"): dr.text((30, y0), s[:150], font=F, fill="#ffd866"); y0 += lh; continue
        x = 30
        for v in ("PASS", "MARGINAL", "WARN", "FAIL"):
            if f" {v} " in s:
                pre, post = s.split(f" {v} ", 1)
                dr.text((x, y0), pre + " ", font=F, fill="#e6e9f2"); x += dr.textlength(pre + " ", font=F)
                dr.text((x, y0), v, font=FB, fill={"PASS": "#4ade80", "MARGINAL": "#ffb020", "WARN": "#ffb020", "FAIL": "#ff5f57"}[v]); x += dr.textlength(v + " ", font=FB)
                dr.text((x, y0), post.lstrip()[:120], font=F, fill="#e6e9f2"); break
        else: dr.text((x, y0), s[:150], font=F, fill="#e6e9f2")
        y0 += lh
        if y0 > H - 20: break
    im.save(path)

if __name__ == "__main__":
    out = engine_output()
    print(out, end="")
    if "--png" in sys.argv[1:]:
        p = os.path.join(ROOT, "deck", "figures", "s7_engine_print.png"); draw(out, p); print("wrote deck/figures/s7_engine_print.png")
