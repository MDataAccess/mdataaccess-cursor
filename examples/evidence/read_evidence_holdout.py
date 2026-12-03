"""Local, frozen-key comparison. This is not a live model or search benchmark."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import random
import re
from statistics import median
from time import perf_counter

from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from read_evidence import _SHAPES, _passages, select_evidence

STOP = set(("what was were is when did does the a an for of to on in after before "
            "at by its as new revised reported projected take effect target cut "
            "rate interest size paid level").split())


def shape(question):
    return "timing" if question.lower().startswith(("when", "on what date")) else "rate"


def words(value):
    return re.findall(r"[\w]+", value.casefold())


def auto_anchor(question):
    # Longest contiguous non-stopword group, first on ties. No source or known answer.
    runs = []
    for w in words(question) + ["the"]:
        if w in STOP:
            if runs and runs[-1]:
                runs.append([])
        else:
            if not runs:
                runs.append([])
            runs[-1].append(w)
    best = max(runs, key=len, default=[])
    return " ".join(best[:4])


def rendered_browser_text(browser, file):
    page = browser.new_page(java_script_enabled=False)
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith("file:") else route.abort())
    page.goto(file.as_uri(), wait_until="domcontentloaded", timeout=12000)
    value = page.locator("body").inner_text(timeout=10000)
    page.close()
    return value


def browser_keyword_result(text, question):
    # Transparent browser-text baseline: rank visible passages by IDF-weighted token overlap.
    # Same query and value-shape requirement, but no literal phrase is required.
    terms = set(words(question)) - STOP
    if not terms:
        return None
    candidates = []
    freq = Counter()
    for a, b in _passages(text):
        piece = text[a:b].strip()
        if 10 <= len(piece) <= 650:
            contained = set(words(piece)) & terms
            freq.update(contained)
            if len(contained) >= min(2, len(terms)) and _SHAPES[shape(question)].search(piece):
                candidates.append((a, piece, contained))
    if not candidates:
        return None
    return max(candidates, key=lambda x: (sum(1 / math.sqrt(freq[w]) for w in x[2]), -x[0]))[1]


def freeze_lookup(inputs_path, snapshots, out_path, chromium):
    spec = json.loads(inputs_path.read_text())
    rows = list(spec["cases"])
    random.Random(42).shuffle(rows)
    docs = {}
    with sync_playwright() as runner:
        with runner.chromium.launch(executable_path=chromium, headless=True, args=["--no-sandbox"]) as browser:
            for source, url in spec["sources"].items():
                file = (snapshots / f"{source}.html").resolve()
                raw = file.read_text(encoding="utf-8")
                soup = BeautifulSoup(raw, "lxml")
                for element in soup(["script", "style", "noscript", "svg", "iframe"]):
                    element.decompose()
                text = soup.get_text(separator="\n", strip=True)
                docs[source] = {
                    "response": {
                        "provider": "mdataaccess", "results": [{"url": url, "text": text}],
                        "trust": {"source_url": url, "source_type": "direct_webpage",
                                  "retrieved_at": datetime.fromtimestamp(file.stat().st_mtime, timezone.utc).isoformat(),
                                  "content_sha256": hashlib.sha256(text.encode()).hexdigest()},
                    },
                    "browser": rendered_browser_text(browser, file),
                    "raw_sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
                }
    output = []
    for case in rows:
        doc = docs[case["source"]]
        question = case["question"]
        start = perf_counter()
        anchor = auto_anchor(question)
        hit = select_evidence(doc["response"], question, [anchor], shape(question)) if len(anchor) >= 2 else {"citation": None}
        citation = hit["citation"]
        if citation:
            src = doc["response"]["results"][0]["text"]
            assert src[citation["start"]:citation["end"]] == citation["quote"]
        ev_time = perf_counter()-start
        start = perf_counter()
        browser = browser_keyword_result(doc["browser"], question)
        b_time = perf_counter()-start
        output.append({"id": case["id"], "anchor": anchor, "evidence": citation["quote"] if citation else None,
                       "browser": browser, "evidence_ms": ev_time*1000, "browser_ms": b_time*1000})
    out_path.write_text(json.dumps({"rows": output, "snapshots_sha256": {k:v["raw_sha256"] for k,v in docs.items()}},
                                  ensure_ascii=True, indent=2))


def norm(value):
    return " ".join(value.casefold().replace("‑", "-").replace("–", "-").split())


def score(result_path, key_path):
    data = json.loads(result_path.read_text())
    key = json.loads(key_path.read_text())
    assert sorted(row["id"] for row in data["rows"]) == sorted(key)
    totals = {}
    detail = []
    for row in sorted(data["rows"], key=lambda x: x["id"]):
        expected = key[row["id"]]
        results = {}
        for mode in ("evidence", "browser"):
            got = row[mode]
            if expected is None:
                label = "false_citation" if got else "correct_abstention"
            else:
                label = "correct_citation" if got and all(norm(x) in norm(got) for x in expected) else (
                    "wrong_citation" if got else "missed")
            results[mode] = label
            totals.setdefault(mode, Counter())[label] += 1
        detail.append({"id": row["id"], "auto_anchor": row["anchor"], **results})
    return {
        "totals": {k:dict(v) for k,v in totals.items()},
        "median_selector_ms": {k: round(median(row[k+"_ms"] for row in data["rows"]),4) for k in totals},
        "snapshots_sha256": data["snapshots_sha256"], "cases": detail,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    run = sub.add_parser("run")
    run.add_argument("questions", type=Path)
    run.add_argument("snapshots", type=Path)
    run.add_argument("output", type=Path)
    run.add_argument("--chromium", default="/usr/bin/chromium")
    grade = sub.add_parser("score")
    grade.add_argument("output", type=Path)
    grade.add_argument("key", type=Path)
    a = parser.parse_args()
    if a.mode == "run":
        freeze_lookup(a.questions, a.snapshots, a.output, a.chromium)
    else:
        print(json.dumps(score(a.output, a.key), indent=2))
