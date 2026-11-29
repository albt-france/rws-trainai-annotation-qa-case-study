"""Collect the public data used in the case study (official APIs only, at most 1 request per second).

Sources (all checked on 29 Nov 2026):
  1. Lever API - the French AI Data Specialist posting of RWS
  2. Lever API - the whole RWS job board (145 postings on the collection date)
  3. Hugging Face datasets-server - French rows of the public Aya dataset (CohereLabs/aya_dataset, Apache-2.0)
  4. Eurostat API - share of enterprises (10+ employees) using at least one AI technology, France and EU27

Raw responses are cached in data/raw/public/ (not published). Clean tables go to data/public/:
no person names, no annotator identifier, no Aya texts (only item ids, lengths and computed features).

    python src/collect_public.py            (uses the cache when present)
    python src/collect_public.py --refresh  (calls the APIs again)
"""
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW, PUB = ROOT / "data" / "raw" / "public", ROOT / "data" / "public"
RAW.mkdir(parents=True, exist_ok=True)
PUB.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "rws-case-study/1.0"}
REFRESH = "--refresh" in sys.argv
POSTING_ID = "b1053c62-4efb-400b-b012-8e8113358b03"
URLS = {
    "posting": f"https://api.lever.co/v0/postings/rws/{POSTING_ID}?mode=json",
    "board": "https://api.lever.co/v0/postings/rws?mode=json",
    "aya_meta": "https://huggingface.co/api/datasets/CohereLabs/aya_dataset",
    "eurostat": ("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_eb_ai?geo=FR&geo=EU27_2020"
                 "&size_emp=GE10&indic_is=E_AI_TANY&unit=PC_ENT&nace_r2=C10-S951_X_K&lang=en"),
}
AYA_PAGE = ("https://datasets-server.huggingface.co/filter?dataset=CohereLabs/aya_dataset&config=default&split=train"
            "&where=%22language%22%3D%27French%27&length=100&offset={}")
_last = 0.0
LOG = []


def get_json(name: str, url: str):
    """Return the JSON of url, from the cache when possible; at most 1 call per second; no retry on 4xx/202."""
    global _last
    cache = RAW / f"{name}.json"
    if cache.exists() and not REFRESH:
        return json.loads(cache.read_text(encoding="utf-8"))
    for attempt in range(3):                       # retry only server errors (5xx), with a growing pause
        wait = (1.0 if attempt == 0 else 10.0 * attempt) - (time.time() - _last)
        if wait > 0:
            time.sleep(wait)
        _last = time.time()
        r = requests.get(url, headers=UA, timeout=60)
        LOG.append({"name": name, "url": url, "status": r.status_code, "bytes": len(r.content),
                    "utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
        if r.status_code < 500:
            break
    if r.status_code != 200:
        raise RuntimeError(f"{name}: HTTP {r.status_code} - stopped, no workaround attempted")
    cache.write_text(r.text, encoding="utf-8")
    return r.json()


# --------------------------------------------------------------- Lever
# Titles mostly read "<family> - <language>", but not always ("Brazilian Portuguese - ... SME"), so the family
# comes from keywords, checked in this order.
FAMILIES = [("search engine evaluator", "Search Engine Evaluator"), ("ai data specialist", "AI Data Specialist"),
            ("voice recording", "AI Voice Recording Contributor"), ("subject matter expert", "Subject Matter Expert"),
            ("conversation", "AI Conversation roles"), ("legal annotator", "Legal Annotator"),
            ("linguistic", "Linguistic & quality evaluation"), ("quality rater", "Linguistic & quality evaluation"),
            ("audio evaluation", "Linguistic & quality evaluation")]


def family(title: str) -> str:
    t = re.sub(r"\s+", " ", title.lower())
    return next((f for key, f in FAMILIES if key in t), "Other TrainAI roles")


def lever():
    p = get_json("lever_posting", URLS["posting"])
    cats = p.get("categories", {})
    posting = pd.DataFrame([{
        "posting_id": p["id"], "title": p["text"], "team": cats.get("team"), "commitment": cats.get("commitment"),
        "workplace_type": p.get("workplaceType"), "locations": "; ".join(cats.get("allLocations", [])),
        "created_utc": pd.to_datetime(p["createdAt"], unit="ms", utc=True).strftime("%Y-%m-%d"),
        "hourly_rate_usd": 16.5 if "16.50" in p.get("descriptionPlain", "") + json.dumps(p.get("lists", [])) else None,
        "url": p.get("hostedUrl"),
    }])
    board = get_json("lever_board", URLS["board"])
    rows = []
    for b in board:
        c = b.get("categories", {})
        rows.append({"posting_id": b["id"], "title": b["text"].strip(),
                     "family": family(b["text"]), "team": c.get("team"), "commitment": c.get("commitment"),
                     "workplace_type": b.get("workplaceType"), "country": b.get("country"),
                     "created_utc": pd.to_datetime(b["createdAt"], unit="ms", utc=True).strftime("%Y-%m-%d")})
    jobs = pd.DataFrame(rows)
    jobs["created_year"] = jobs["created_utc"].str[:4].astype(int)
    jobs["french"] = jobs["title"].str.contains("French", case=False)
    posting.to_csv(PUB / "lever_posting.csv", index=False)
    jobs.to_csv(PUB / "lever_board.csv", index=False)
    print(f"lever: posting created {posting.created_utc[0]}, board {len(jobs)} postings, "
          f"families {jobs.family.value_counts().to_dict()}, years {jobs.created_year.value_counts().to_dict()}")


# --------------------------------------------------------------- Aya (French rows)
def aya():
    meta = get_json("aya_meta", URLS["aya_meta"])
    lic = next((t.split(":", 1)[1] for t in meta.get("tags", []) if t.startswith("license:")), "")
    first = get_json("aya_fr_0000", AYA_PAGE.format(0))
    total = first["num_rows_total"]
    rows = [r["row"] for r in first["rows"]]
    for off in range(100, total, 100):
        rows += [r["row"] for r in get_json(f"aya_fr_{off:04d}", AYA_PAGE.format(off))["rows"]]
    df = pd.DataFrame(rows)[["inputs", "targets", "annotation_type"]]   # only these columns are kept: no person identifier
    q = df["inputs"].fillna("")
    t = df["targets"].fillna("")
    items = pd.DataFrame({
        "item_id": [f"I{i + 1:04d}" for i in range(len(df))],
        "annotation_type": df["annotation_type"],
        "prompt_chars": q.str.len(), "response_chars": t.str.len(),
        "response_words": t.str.split().str.len(),
        "response_sentences": t.str.count(r"[.!?…]+(?:\s|$)").clip(lower=1),
        "response_questions": t.str.count(r"\?"),
        "response_digits": t.str.count(r"\d+"),
        "response_capitalised_words": t.str.count(r"(?<![.!?]\s)(?<!^)\b[A-ZÉÈÀÂÎÔÛÇ][a-zéèàâêîôûç]+"),
        "has_list": t.str.contains(r"(?m)^\s*(?:[-*•]|\d+[.)])\s"),
    })
    items.to_csv(PUB / "aya_french_items.csv", index=False)
    (PUB / "aya_meta.json").write_text(json.dumps({"license": lic,
                                                   "french_rows": total, "train_rows": 202362, "test_rows": 1750},
                                                  indent=1), encoding="utf-8")
    print(f"aya: license {lic}, French rows {total} (expected 1422), columns kept {list(items.columns)[:4]}...")


# --------------------------------------------------------------- Eurostat
def eurostat():
    j = get_json("eurostat_ai", URLS["eurostat"])
    geo = j["dimension"]["geo"]["category"]["index"]
    yrs = j["dimension"]["time"]["category"]["index"]
    n_t = len(yrs)
    rows = []
    for g, gi in geo.items():
        for y, yi in yrs.items():
            v = j["value"].get(str(gi * n_t + yi))
            if v is not None:
                rows.append({"geo": g, "year": int(y), "pct_enterprises_using_ai": v})
    df = pd.DataFrame(rows).sort_values(["geo", "year"])
    df.to_csv(PUB / "eurostat_ai_use.csv", index=False)
    print("eurostat:", df.pivot(index="year", columns="geo", values="pct_enterprises_using_ai").to_dict())


if __name__ == "__main__":
    lever()
    aya()
    eurostat()
    if LOG:
        log = pd.DataFrame(LOG)
        path = RAW / "http_log.csv"
        log.to_csv(path, mode="a", header=not path.exists(), index=False)
        print("HTTP calls:", len(log), "status codes", log.status.value_counts().to_dict())
