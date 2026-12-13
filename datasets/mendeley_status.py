#!/usr/bin/env python3
"""Record what the three candidate Mendeley datasets contain and whether their files can be downloaded from here.

    python3 datasets/mendeley_status.py      ->  results_mendeley_datasets.json

  zh58byr53c  Stanford parallel-connected cells, full factorial (study 3: measured branch currents)
  bf6fksxpp2  LG M50 core temperature, Gulsoy et al. 2022 (study 4: core/surface 2-node thermal)
  ssrgfmb8vw  3 parallel-connected cells, 78 modules (alternative for study 3)

Uses Mendeley's public API (metadata) and tries the first bytes of one file per dataset with a plain curl request.
Nothing is analysed; when a download is refused, the dependent study is BLOCKED and says so. Network-dependent, so not
part of reproduce.py.
"""
import json, subprocess, time

IDS = {"zh58byr53c": "study 3: Stanford parallel strings", "bf6fksxpp2": "study 4: LG M50 core/surface", "ssrgfmb8vw": "study 3 (alternative)"}
API = "https://data.mendeley.com/public-api/datasets/"


def curl_json(url):
    r = subprocess.run(["curl", "-s", "-m", "40", url], capture_output=True, text=True)
    return json.loads(r.stdout)


def first_bytes(url):
    r = subprocess.run(["curl", "-s", "-L", "-r", "0-99", "-o", "/dev/null", "-w", "%{http_code}", "-m", "40", url], capture_output=True, text=True)
    return r.stdout.strip()


def main():
    out = dict(checked_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), api=API, datasets={})
    for did, use in IDS.items():
        try:
            d = curl_json(API + did)
        except Exception as e:
            out["datasets"][did] = dict(use=use, metadata="failed: " + str(e)[:120]); continue
        fs = d.get("files", [])
        test = fs[0] if fs else None
        code = first_bytes(test["content_details"]["download_url"]) if test else None
        out["datasets"][did] = dict(
            use=use, name=d.get("name"), version=d.get("version"), licence=(d.get("data_licence") or {}).get("short_name"),
            n_files=len(fs), total_MB=round(sum(f.get("size", 0) for f in fs) / 1e6, 1),
            files_sample=[dict(name=f["filename"], MB=round(f.get("size", 0) / 1e6, 2)) for f in fs[:12]],
            download_test=dict(file=test["filename"] if test else None, http_code=code),
            status="DOWNLOADABLE" if code in ("200", "206") else "BLOCKED: file download refused (HTTP %s); metadata only" % code)
        print(did, out["datasets"][did]["status"], out["datasets"][did]["n_files"], out["datasets"][did]["total_MB"], "MB")
    json.dump(out, open("results_mendeley_datasets.json", "w"), indent=1)


if __name__ == "__main__":
    main()
