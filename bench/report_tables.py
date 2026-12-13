#!/usr/bin/env python3
"""Extract the measured tables of the bench report (PDF) into bench/report_tables.json.

    python3 bench/report_tables.py        ->  bench/report_tables.json

The raw ESP32 logger CSV files (T1-T5) are archived offline (bench/report/README.md), so bench/calibrate.py cannot be
re-run on the real data from this repository. The PDF does hold every hand-logged table (multimeter, clamp meter,
e-load). This script reads them with pdfplumber, exactly as printed; no value is edited, smoothed or added.

Tables taken: T1 (0.56 A capacity / pseudo-OCV curve), T2 (heating, 4.79 -> 4.30 A, still air), T3 (5 A drop at room
and warm box), T4 (5 A / 2 A pulses at 100, 50, 20, 15 % SOC, and the invalid 10 % run 1, kept with its flag), T5b (busbar
strip drops at 9.96 A; the report's exclusions are kept as flags).
The 180 s T2 row was missed on the sheet; the value recovered from the logger (printed in the note) is kept, flagged.
"""
import hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.join(HERE, "report", "BESS-Twin_Bench_Test_Report_T1-T7.pdf")
OUT = os.path.join(HERE, "report_tables.json")
NUM = r"(-?\d+(?:\.\d+)?)"


def pages():
    import logging, pdfplumber
    logging.getLogger("pdfminer").setLevel(logging.ERROR)
    with pdfplumber.open(PDF) as pdf:
        return [p.extract_text() or "" for p in pdf.pages]


def t4(txt):
    blocks, cur = [], None
    for ln in txt.splitlines():
        m = re.search(r"SOC (\d+) % \(actual " + NUM + r" %\)", ln)
        if m:
            cur = dict(soc_target=int(m.group(1)), soc_actual=float(m.group(2)) / 100.0, valid="invalid" not in ln, pulses=[])
            blocks.append(cur); continue
        m = re.match(r"(\d) \((\d) A\) " + " ".join([NUM] * 7) + r"\s*$", ln)
        if m and cur is not None:
            v = [float(x) for x in m.groups()[2:]]
            cur["pulses"].append(dict(pulse=int(m.group(1)), I_A=v[0], V_before=v[1], V_1s=v[2], V_30s=v[3],
                                      V_rest5=v[4], V_rest150=v[5], T_end_C=v[6]))
    return blocks


def t2(txt):
    rows = []
    sec = txt[txt.index("4. T2"):txt.index("T2 analysis")]
    for ln in sec.splitlines():
        m = re.match(r"(\d+) (?:OFF )?" + " ".join([NUM] * 4) + r"\b", ln)
        if m and not ln.startswith("0 (pre)"):
            t, I, V, T, A = (float(x) for x in m.groups())
            rows.append(dict(t_s=t, I_A=I, V=V, T_cell_C=T, T_amb_C=A))
        m = re.match(r"180 — — — —", ln)
        if m:
            rows.append(dict(t_s=180.0, I_A=None, V=3.953, T_cell_C=27.68, T_amb_C=None, note="missed on sheet; logger CSV value"))
    pre = re.search(r"0 \(pre\) 0 " + NUM + " " + NUM + " " + NUM, sec)
    rows.insert(0, dict(t_s=0.0, I_A=0.0, V=float(pre.group(1)), T_cell_C=float(pre.group(2)), T_amb_C=float(pre.group(3)), note="before load"))
    rows.sort(key=lambda r: r["t_s"])
    return rows


def t3(txt):
    sec = txt[txt.index("T3: elevated"):txt.index("T3 analysis")]
    rows = []
    for ln in sec.splitlines():
        m = re.match(r"(Room temp|Warm box)(?: \(repeat\))? " + " ".join([NUM] * 4), ln)
        if m:
            T, V0, V2, I = (float(x) for x in m.groups()[1:])
            rows.append(dict(condition=m.group(1), T_end_C=T, V0=V0, V_2s=V2, I_A=I))
    return rows


def t5b(txt):
    sec = txt[txt.index("T5b: busbar strip voltage drop (Day"):txt.index("T5b analysis")]
    rows = []
    for ln in sec.splitlines():
        m = re.match(r"(\d)( \(try 1\))? (Ni \(\?\)|Ni|Cu-Ni) 40 × 8 × (0\.\d+) " + NUM + " " + NUM, ln)
        if m:
            used = m.group(2) is None and m.group(3) != "Ni (?)"
            rows.append(dict(strip=int(m.group(1)), material=m.group(3), t_mm=float(m.group(4)), I_A=float(m.group(5)),
                             drop_mV=float(m.group(6)), used_in_calibration=used,
                             note=("probe on clamp, repeated" if m.group(2) else ("roll 2, nickel-plated steel suspected; excluded in the report" if not used else ""))))
    return rows


def t1(txt):
    sec = txt[txt.index("9. T1"):txt.index("End: 2.5 V")]
    pts = []
    for ln in sec.splitlines():
        for m in re.finditer(r"(\d+(?:\.\d)?) 0\.56 (\d\.\d{3}) (\d+\.\d|—)", ln):
            pts.append(dict(t_min=float(m.group(1)), I_A=0.56, V=float(m.group(2)),
                            T_C=None if m.group(3) == "—" else float(m.group(3))))
    pts.sort(key=lambda r: r["t_min"])
    return pts


def main():
    P = pages(); full = "\n".join(P)
    out = dict(source="bench/report/BESS-Twin_Bench_Test_Report_T1-T7.pdf (Rev 1.0), extracted with pdfplumber",
               pdf_sha256=hashlib.sha256(open(PDF, "rb").read()).hexdigest(),
               note="Hand-logged table values exactly as printed. Raw 10 Hz logger CSVs are archived offline (not in the repository).",
               protocol_T4="rest 30 s; 3 x (5 A for 30 s, 150 s rest); 2 A for 30 s, 150 s rest (bench/BENCH_TEST_GUIDE.md, T4)",
               T1_capacity_Ah=2.748, T1=t1(full), T2=t2(full), T3=t3(full), T4=t4(full), T5b=t5b(full))
    assert len(out["T4"]) == 5 and all(len(b["pulses"]) == 4 for b in out["T4"]), "T4 parse"
    assert len(out["T5b"]) == 9 and sum(r["used_in_calibration"] for r in out["T5b"]) == 6, out["T5b"]
    assert len(out["T3"]) == 4 and len(out["T2"]) == 17 and len(out["T1"]) == 45, (len(out["T3"]), len(out["T2"]), len(out["T1"]))
    json.dump(out, open(OUT, "w"), indent=1)
    print("wrote", OUT, "T4 blocks", [(b["soc_target"], b["valid"]) for b in out["T4"]], "T2 rows", len(out["T2"]), "T1 pts", len(out["T1"]))


if __name__ == "__main__":
    main()
