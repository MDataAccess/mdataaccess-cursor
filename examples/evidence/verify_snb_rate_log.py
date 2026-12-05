"""Replay three arrivals against manually transcribed direct-source observations."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter

from snb_pdf_decision import ORIGIN, _extract_first_page
from snb_release_workflow import extract_html_text, local_loader, run_release
from snb_rate_log import update_log

ROOT = ORIGIN + "/en/publications/communication/press-releases-restricted/pre_"
DIRECT = Path(__file__).with_name("snb-direct-observations.tsv")
BATCHES = [
    ("20241212", "20250320", "20250619_2"),
    ("20260319", "20251211", "20250619_2"),
    ("20250925", "20260319"),
]


def replay(folder):
    reads = []
    load = local_loader(folder)

    def tracked(url):
        reads.append(url)
        return load(url)

    def fetch(url):
        return run_release(url, tracked, snapshot_at="2026-12-05T23:00:00Z")

    rows, actions = [], []
    for batch in BATCHES:
        rows, steps = update_log(rows, [ROOT + slug for slug in batch], fetch)
        actions.extend(steps)
    return rows, actions, reads


def validate(folder, rows):
    manual = {}
    for line in DIRECT.read_text().splitlines():
        slug, rate, date, medium = line.split("\t")
        manual[ROOT + slug] = (rate, date or None, medium)
    actual = {r["release_url"]: (r["policy_rate_percent"], r["effective_date"], r["source"]) for r in rows}
    assert actual == manual
    assert [r["release_date"] for r in rows] == sorted(r["release_date"] for r in rows)
    load = local_loader(folder)
    verified = 0
    for row in rows:
        prov = row["provenance"]
        if row["source"] == "html":
            text = extract_html_text(load(row["release_url"]).decode())
            h = prov["content_sha256"]
        else:
            data = load(row["rate_evidence"]["url"].removesuffix("#page=1"))
            assert sha256(data).hexdigest() == prov["pdf_sha256"]
            text, h = _extract_first_page(data), prov["page_text_sha256"]
        assert sha256(text.encode()).hexdigest() == h
        for name in ("rate_evidence", "date_evidence"):
            e = row[name]
            if e is not None:
                q = text[e["start"]:e["end"]]
                assert q == e["quote"] and sha256(q.encode()).hexdigest() == e["quote_sha256"]
                verified += 1
    return verified


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    folder = p.parse_args().folder
    timings = []
    for _ in range(11):
        start = perf_counter()
        rows, actions, reads = replay(folder)
        timings.append(perf_counter() - start)
    receipts = Counter(status for _, status in actions)
    assert receipts == {"added": 6, "already_logged": 2}
    assert len(reads) == 8
    print(f"{len(rows)} rows, {validate(folder, rows)} valid citations, {receipts}")
    print(f"{len(reads)} source reads, median structured local replay {median(timings)*1000:.1f} ms (11 runs)")


if __name__ == "__main__":
    main()
