"""Replay the offline workflow and compare response size with raw extracted text."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from snb_pdf_decision import ORIGIN, _extract_first_page
from snb_release_workflow import extract_html_text, local_loader, run_release

KEY = {
    # Rate and announced effective date (if any); human-checked against official sources.
    "20240321": ("1.5", "2024-03-22", "pdf"),
    "20240620": ("1.25", "2024-06-21", "pdf"),
    "20240926": ("1.0", "2024-09-27", "pdf"),
    "20241212": ("0.5", "2024-12-13", "pdf"),
    "20250619_2": ("0", "2025-06-20", "html"),
    "20260618": ("0", None, "html"),
    "20260924": ("0", None, "html"),
}


def report(folder):
    load = local_loader(folder)
    totals = {"reads": 0, "raw_text_bytes": 0, "response_bytes": 0}
    for release, (rate, date, route) in KEY.items():
        url = ORIGIN + f"/en/publications/communication/press-releases-restricted/pre_{release}"
        log = []

        def tracked(link):
            log.append(link)
            return load(link)

        out = run_release(url, tracked, snapshot_at="2026-12-05T23:00:00+00:00")
        assert out["reads"] == log, (release, log)
        assert out["status"] == "decision_found" and out["medium"] == route, out
        assert len(log) == (1 if route == "html" else 2)
        source = extract_html_text(load(url).decode("utf-8"))
        raw_size = len(source.encode())
        if route == "pdf":
            page = _extract_first_page(load(log[-1]))
            raw_size += len(page.encode())
            source = page
            assert out["provenance"]["pdf_sha256"] == sha256(load(log[-1])).hexdigest()
            assert out["provenance"]["page_text_sha256"] == sha256(source.encode()).hexdigest()
        else:
            assert out["provenance"]["content_sha256"] == sha256(source.encode()).hexdigest()
        for k, value in (("policy_rate", rate), ("effective_date", date)):
            fld = out["fields"][k]
            if value is None:
                assert fld["status"] == "no_supported_value_in_extracted_text" and "evidence_id" not in fld
                continue
            assert fld["status"] == "supported" and fld["value"] == value, (release, k, fld)
            e = out["evidence"][fld["evidence_id"]]
            expected_url = log[-1] + ("#page=1" if route == "pdf" else "")
            assert e["url"] == expected_url
            assert e["quote"] == source[e["start"]:e["end"]]
            assert e["quote_sha256"] == sha256(e["quote"].encode()).hexdigest()
        result_size = len(json.dumps(out, ensure_ascii=False, separators=(",", ":")).encode())
        for k, n in (("reads", len(log)), ("raw_text_bytes", raw_size), ("response_bytes", result_size)):
            totals[k] += n
        print(release, route, len(log), raw_size, result_size)
    print(totals)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    report(parser.parse_args().folder)
