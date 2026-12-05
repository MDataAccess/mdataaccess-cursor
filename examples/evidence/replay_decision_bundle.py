"""Replay four development releases and one follow-up from a directory of saved HTML files.

Install beautifulsoup4 and lxml for this replay only. Download the direct URLs
listed in DECISION-BUNDLE.md as fed.html, ecb.html, snb.html, boj.html and ecb_hold.html.
This script never makes network requests and never writes the downloaded text.
"""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path

from bs4 import BeautifulSoup

from decision_bundle import extract_decision

CASES = {
    "fed": ("https://www.federalreserve.gov/newsevents/pressreleases/monetary20241107a.htm",
            {"target_range": {"lower": "4.5", "upper": "4.75"}, "effective_date": None}),
    "ecb": ("https://www.ecb.europa.eu/press/pr/date/2025/html/ecb.mp250605~3b5f67d007.en.html",
            {"deposit_rate": "2.00", "refinancing_rate": "2.15",
             "marginal_lending_rate": "2.40", "effective_date": "2025-06-11"}),
    "snb": ("https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20250619_2",
            {"policy_rate": "0", "effective_date": "2025-06-20",
             "above_threshold_discount": "0.25", "threshold_amount": None}),
    "boj": ("https://www.boj.or.jp/en/mopo/mpmdeci/state_2025/k250124a.htm",
            {"overnight_call_target": "0.5", "effective_date": "2025-01-27", "next_meeting_target": None}),
    "ecb_hold": ("https://www.ecb.europa.eu/press/pr/date/2025/html/ecb.mp251030~cf0540b5c0.en.html",
                 {"deposit_rate": "2.00", "refinancing_rate": "2.15",
                  "marginal_lending_rate": "2.40", "effective_date": None}),
}


def replay(folder):
    passed = failed = 0
    for bank, (url, expected) in CASES.items():
        path = folder / f"{bank}.html"
        raw = path.read_bytes()
        soup = BeautifulSoup(raw, "lxml")
        for tag in soup.select("script, style, noscript, template"):
            tag.decompose()
        for tag in soup.select("p,li"):
            if not tag.find(["p", "li"]):
                normalized = " ".join(" ".join(tag.stripped_strings).split())
                tag.clear()
                tag.append(normalized)
        text = soup.get_text("\n", strip=True)
        # File mtime is used as the local snapshot timestamp, not authenticated.
        stamp = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat()
        out = extract_decision({
            "provider": "mdataaccess",
            "results": [{"url": url, "text": text}],
            "trust": {"source_url": url, "retrieved_at": stamp, "source_type": "direct_webpage",
                      "content_sha256": sha256(text.encode()).hexdigest()},
        })
        assert set(out["fields"]) == set(expected)
        for key, value in expected.items():
            f = out["fields"][key]
            if value is None:
                good = f["status"] == "no_supported_value_in_extracted_text" and "evidence_id" not in f and "value" not in f
            elif f["status"] == "supported" and f.get("value") == value:
                e = out["evidence"][f["evidence_id"]]
                q = text[e["start"]:e["end"]]
                good = q == e["quote"] and sha256(q.encode()).hexdigest() == e["quote_sha256"]
                if key == "overnight_call_target":
                    good = good and f.get("approximate") is True
            else:
                good = False
            passed += good
            failed += not good
            if not good:
                print(f"{bank}.{key}: expected {value!r}, got {f!r}")
        size = len(json.dumps(out, ensure_ascii=False, separators=(",", ":")).encode())
        print(f"{bank}: {size:,} bytes, {len(out['evidence'])} distinct passages; HTML sha256 {sha256(raw).hexdigest()}")
    print(f"Fields matching scorecard: {passed}; failures: {failed}")
    return int(bool(failed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html_folder", type=Path)
    raise SystemExit(replay(parser.parse_args().html_folder))
