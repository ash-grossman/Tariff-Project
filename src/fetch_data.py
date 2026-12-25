import json
import re
import time
from pathlib import Path
import requests

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

STD_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

NAICS3_META = [
    ("311", "Food Manufacturing", "ND", "CES3231100001", "CES3231100002", "CES3231100003", "IPG311S", "PCU311311"),
    ("312", "Beverage & Tobacco", "ND", "CES3231200001", "CES3231200002", "CES3231200003", "IPG312S", "PCU312312"),
    ("313", "Textile Mills", "ND", "CES3231300001", "CES3231300002", "CES3231300003", "IPG313A4S", "PCU313313"),
    ("314", "Textile Product Mills", "ND", "CES3231400001", "CES3231400002", "CES3231400003", "IPG313A4S", "PCU314314"),
    ("315", "Apparel", "ND", "CES3231500001", "CES3231500002", "CES3231500003", "IPG315A6S", "PCU315315"),
    ("316", "Leather & Allied Products", "ND", "CES3231600001", "CES3231600002", "CES3231600003", "IPG315A6S", "PCU316316"),
    ("321", "Wood Products", "D", "CES3132100001", "CES3132100002", "CES3132100003", "IPG321S", "PCU321321"),
    ("322", "Paper", "ND", "CES3232200001", "CES3232200002", "CES3232200003", "IPG322S", "PCU322322"),
    ("323", "Printing & Related Support", "ND", "CES3232300001", "CES3232300002", "CES3232300003", "IPG323S", "PCU323323"),
    ("324", "Petroleum & Coal Products", "ND", "CES3232400001", "CES3232400002", "CES3232400003", "IPG324S", "PCU324324"),
    ("325", "Chemicals", "ND", "CES3232500001", "CES3232500002", "CES3232500003", "IPG325S", "PCU325325"),
    ("326", "Plastics & Rubber Products", "ND", "CES3232600001", "CES3232600002", "CES3232600003", "IPG326S", "PCU326326"),
    ("327", "Nonmetallic Mineral Products", "D", "CES3132700001", "CES3132700002", "CES3132700003", "IPG327S", "PCU327327"),
    ("331", "Primary Metals", "D", "CES3133100001", "CES3133100002", "CES3133100003", "IPG331S", "PCU331331"),
    ("332", "Fabricated Metal Products", "D", "CES3133200001", "CES3133200002", "CES3133200003", "IPG332S", "PCU332332"),
    ("333", "Machinery", "D", "CES3133300001", "CES3133300002", "CES3133300003", "IPG333S", "PCU333333"),
    ("334", "Computer & Electronic Products", "D", "CES3133400001", "CES3133400002", "CES3133400003", "IPG334S", "PCU334334"),
    ("335", "Electrical Equipment & Appliances", "D", "CES3133500001", "CES3133500002", "CES3133500003", "IPG335S", "PCU335335"),
    ("336", "Transportation Equipment", "D", "CES3133600001", "CES3133600002", "CES3133600003", "IPG336S", "PCU336336"),
    ("337", "Furniture & Related Products", "D", "CES3133700001", "CES3133700002", "CES3133700003", "IPG337S", "PCU337337"),
    ("339", "Miscellaneous Durable Goods", "D", "CES3133900001", "CES3133900002", "CES3133900003", "IPG339S", "PCU339339"),
]

EXTRA_FRED = [
    "MANEMP", "DMANEMP", "NDMANEMP", "IPMAN", "CES3232900001",
    "MCOILBRENTEU", "HOUST",
    "PCU311---311---", "PCU321---321---", "PCU322---322---", "PCU323---323---",
    "PCU324---324---", "PCU325---325---", "PCU326---326---", "PCU327---327---",
    "PCU331---331---", "PCU332---332---", "PCU333---333---", "PCU334---334---",
    "PCU335---335---", "PCU336---336---", "PCU337---337---", "PCU339---339---",
    "PCU313---313---", "PCU314---314---", "PCU315---315---", "PCU316---316---",
    "PCU312---312---", "PCUOMFGOMFG",
]

def download_fred_series(sid, out_dir):
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"
    try:
        r = requests.get(url, headers=STD_HEADERS, timeout=18)
        if r.status_code == 200 and len(r.text) > 50 and "date" in r.text[:60].lower():
            lines = r.text.strip().splitlines()
            (out_dir / f"{sid}.csv").write_text(r.text, encoding="utf-8")
            return {"status": "ok", "rows": len(lines) - 1, "last": lines[-1]}
        return {"status": f"http_{r.status_code}"}
    except Exception as e:
        return {"status": "error", "error": str(e)}

def fetch_fred_all():
    out_dir = RAW_DIR / "fred"
    out_dir.mkdir(parents=True, exist_ok=True)
    all_ids = set(EXTRA_FRED)
    for row in NAICS3_META:
        all_ids.update([row[3], row[4], row[5], row[6]])
    summary = {}
    ok_cnt = 0
    for sid in sorted(all_ids):
        res = download_fred_series(sid, out_dir)
        summary[sid] = res
        if res["status"] == "ok":
            ok_cnt += 1
        time.sleep(0.08)
    print(f"Downloaded {ok_cnt}/{len(all_ids)} FRED series.")
    return summary

def fetch_census_trade():
    out_dir = RAW_DIR / "census_trade"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {}

    partners = {
        "world": "-",
        "china": "5700",
        "canada": "1220",
        "mexico": "2010",
    }
    for label, cty in partners.items():
        url = (
            "https://api.census.gov/data/timeseries/intltrade/imports/naics"
            f"?get=NAICS,NAICS_LDESC,COMM_LVL,CTY_CODE,CON_VAL_MO,CAL_DUT_MO,GEN_VAL_MO"
            f"&COMM_LVL=NA3&CTY_CODE={cty}&time=from+2024-01"
        )
        try:
            r = requests.get(url, headers=STD_HEADERS, timeout=30)
            if r.status_code == 200 and r.text.strip().startswith("["):
                data = r.json()
                (out_dir / f"imports_naics3_{label}.json").write_text(
                    json.dumps(data), encoding="utf-8"
                )
                summary[f"imports_{label}"] = {"status": "ok", "rows": len(data) - 1}
                print(f"[CENSUS] imports_{label}: {len(data)-1} rows")
            else:
                summary[f"imports_{label}"] = {"status": f"http_{r.status_code}", "preview": r.text[:160]}
                print(f"[CENSUS] imports_{label} HTTP {r.status_code}: {r.text[:120]}")
        except Exception as e:
            summary[f"imports_{label}"] = {"status": "error", "error": str(e)}
            print(f"[CENSUS] imports_{label} FAILED: {e}")
        time.sleep(0.25)

    for label, cty in [("world", "-"), ("china", "5700")]:
        url = (
            "https://api.census.gov/data/timeseries/intltrade/exports/naics"
            f"?get=NAICS,COMM_LVL,CTY_CODE,ALL_VAL_MO"
            f"&COMM_LVL=NA3&CTY_CODE={cty}&time=from+2024-01"
        )
        try:
            r = requests.get(url, headers=STD_HEADERS, timeout=30)
            if r.status_code == 200 and r.text.strip().startswith("["):
                data = r.json()
                (out_dir / f"exports_naics3_{label}.json").write_text(
                    json.dumps(data), encoding="utf-8"
                )
                summary[f"exports_{label}"] = {"status": "ok", "rows": len(data) - 1}
                print(f"[CENSUS] exports_{label}: {len(data)-1} rows")
            else:
                summary[f"exports_{label}"] = {"status": f"http_{r.status_code}", "preview": r.text[:160]}
                print(f"[CENSUS] exports_{label} HTTP {r.status_code}")
        except Exception as e:
            summary[f"exports_{label}"] = {"status": "error", "error": str(e)}
            print(f"[CENSUS] exports_{label} FAILED: {e}")
        time.sleep(0.25)

    return summary

def fetch_bea_io():
    out_dir = RAW_DIR / "bea_io"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {}
    try:
        idx = requests.get("https://www.bea.gov/industry/input-output-accounts-data", headers=STD_HEADERS, timeout=25)
        if idx.status_code == 200:
            links = re.findall(r'https?://[^\s"\'<>]+\.xlsx', idx.text, flags=re.IGNORECASE)
            rel_links = re.findall(r'href="([^"]+\.xlsx)"', idx.text, flags=re.IGNORECASE)
            all_links = set(links)
            for rl in rel_links:
                if rl.startswith("/"):
                    all_links.add("https://www.bea.gov" + rl)
                elif rl.startswith("http"):
                    all_links.add(rl)
            picked = []
            for lk in sorted(all_links):
                low = lk.lower()
                if ("import" in low and ("sum" in low or "summary" in low)) or (
                    "use" in low and ("sum" in low or "summary" in low) and "pro" in low
                ):
                    picked.append(lk)
            for lk in picked[:3]:
                fname = lk.split("/")[-1]
                r = requests.get(lk, headers=STD_HEADERS, timeout=35)
                if r.status_code == 200 and len(r.content) > 10000:
                    (out_dir / fname).write_bytes(r.content)
                    summary[fname] = {"status": "ok", "bytes": len(r.content), "url": lk}
                    print(f"[BEA-IO] {fname}: {len(r.content):,} bytes")
            summary["discovered_xlsx_count"] = len(all_links)
            if not picked:
                summary["sample_links"] = sorted(all_links)[:10]
    except Exception as e:
        summary["error"] = str(e)
        print(f"[BEA-IO] discovery failed: {e}")

    if not any(v.get("status") == "ok" for v in summary.values() if isinstance(v, dict)):
        fallbacks = [
            "https://apps.bea.gov/industry/xls/io-annual/ImportMatrices_Before_Redefinitions_SUM_1997-2023.xlsx",
            "https://apps.bea.gov/industry/xls/io-annual/ImportMatrices_Before_Redefinitions_SUM_1997-2024.xlsx",
            "https://apps.bea.gov/industry/xls/io-annual/IOUse_Before_Redefinitions_PRO_1997-2023_Summary.xlsx",
            "https://apps.bea.gov/industry/xls/io-annual/IOUse_Before_Redefinitions_PRO_1997-2024_Summary.xlsx",
        ]
        for lk in fallbacks:
            fname = lk.split("/")[-1]
            try:
                r = requests.get(lk, headers=STD_HEADERS, timeout=30)
                if r.status_code == 200 and len(r.content) > 10000:
                    (out_dir / fname).write_bytes(r.content)
                    summary[fname] = {"status": "ok", "bytes": len(r.content), "url": lk}
                    print(f"[BEA-IO fallback] {fname}: {len(r.content):,} bytes")
            except Exception:
                pass
    return summary

def main():
    manifest = {
        "fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "fred": fetch_fred_all(),
        "census_trade": fetch_census_trade(),
        "bea_io": fetch_bea_io(),
    }
    (RAW_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("Data acquisition complete.")

if __name__ == "__main__":
    main()
