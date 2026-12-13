#!/usr/bin/env python3
"""Download the four public datasets used by public_datasets_study.py into datasets/raw/ (about 1.3 GB).

Mirrors are the bsebench-org copies on Hugging Face (CC BY 4.0, original records cited in each
dataset's README). Original homes:
  LG HG2      https://data.mendeley.com/datasets/cp3473x7xv/3
  Panasonic   https://data.mendeley.com/datasets/wykht8y7tg/1
  NASA RW     https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/
  TUM VTC5A   https://doi.org/10.14459/2023MP1713382
  Molicel P42A (McMaster/Stanford, Sci. Data 2025)  https://doi.org/10.17605/OSF.IO/9CEAV
  CALCE INR18650-20R  https://calce.umd.edu/battery-data
  India (checked, not counted): Mendeley 7dkmgbspfg (SR University, Warangal)
Usage: python3 datasets/fetch_public_datasets.py [--only hg2,panasonic,nasa,tum,p42a,calce,india]
"""
import json
import os
import sys
import urllib.request
import zipfile

HF = "https://huggingface.co/datasets/bsebench-org"
RAW = os.environ.get("BESS_DATASETS", os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw"))
TUM_CELLS = (425, 401, 402, 426, 403, 406)


def get(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    print("  ", os.path.basename(dest))
    urllib.request.urlretrieve(url, dest + ".part")
    os.replace(dest + ".part", dest)


def tree(repo):
    with urllib.request.urlopen(f"https://huggingface.co/api/datasets/bsebench-org/{repo}/tree/main?recursive=true") as r:
        return [x["path"] for x in json.load(r) if x.get("type") == "file"]


def hg2():
    z = os.path.join(RAW, "hg2", "hg2.zip")
    get(f"{HF}/mcmaster-lg-hg2-kollmeyer-2020-raw/resolve/main/raw/cp3473x7xv-3.zip", z)
    with zipfile.ZipFile(z) as f:
        f.extractall(os.path.join(RAW, "hg2"))


def panasonic():
    for p in tree("panasonic-kollmeyer-2018"):
        if p.endswith(".parquet"):
            get(f"{HF}/panasonic-kollmeyer-2018/resolve/main/{p}", os.path.join(RAW, "panasonic", os.path.basename(p)))


def nasa():
    for i in range(13, 29):
        get(f"{HF}/nasa-rw-2014/resolve/main/RW{i}.parquet", os.path.join(RAW, "nasa_rw", f"RW{i}.parquet"))


def tum():
    base = f"{HF}/tum-wildfeuer-vtc5a-aging-2023-raw/resolve/main/source"
    get(f"{base}/m1734374/bawaii_cell_overview_publication_corrected.xlsx", os.path.join(RAW, "tum_vtc5a", "overview.xlsx"))
    sums = os.path.join(RAW, "tum_vtc5a", "SHA256SUMS.txt")
    get(f"{HF}/tum-wildfeuer-vtc5a-aging-2023-raw/resolve/main/SHA256SUMS.txt", sums)
    for line in open(sums):
        p = line.split()[-1]
        if "/CU_Cyclic/" in p and any(f"BW-VTC-{c}_" in p for c in TUM_CELLS):
            get(f"{HF}/tum-wildfeuer-vtc5a-aging-2023-raw/resolve/main/{p}", os.path.join(RAW, "tum_vtc5a", "cu", os.path.basename(p)))


def p42a():
    base = f"{HF}/mcmaster-highpower-stochastic-2025-raw/resolve/main/Dataset_Molicell_P42A"
    for f in ("HCGT.mat", "fresh_capacity.mat"):
        get(f"{base}/src/{f}", os.path.join(RAW, "p42a", f))
    for p in tree("mcmaster-highpower-stochastic-2025-raw"):
        if "/phase_1/" in p and p.endswith(".csv"):
            get(f"{HF}/mcmaster-highpower-stochastic-2025-raw/resolve/main/{p}", os.path.join(RAW, "p42a", "p1", os.path.basename(p)))


def calce():
    for p in tree("calce-inr-20r-2014"):
        if p.endswith(".parquet"):
            get(f"{HF}/calce-inr-20r-2014/resolve/main/{p}", os.path.join(RAW, "calce", os.path.basename(p)))


def india():
    get(f"{HF}/veeramsetty-ev-soc-2026-raw/resolve/main/source/charging%20and%20discharging%20(1).xlsx", os.path.join(RAW, "india", "soc.xlsx"))


if __name__ == "__main__":
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else ["hg2", "panasonic", "nasa", "tum", "p42a", "calce", "india"]
    for name in only:
        print(name); globals()[name]()
    print("done:", RAW)
