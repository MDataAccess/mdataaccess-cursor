"""Verify values and page evidence against seven locally saved official PDFs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from snb_pdf_decision import ORIGIN, _extract_first_page, extract_pdf_decision, find_assessment_pdf

ASSETS = ORIGIN + "/public/asset/en/www-snb-ch/publications/communication/press-releases-restricted"
KEY = {
    # policy rate, effective date, above-threshold rate, above-threshold discount
    "20240321": ("1.5", "2024-03-22", "1.0", None),
    "20240926": ("1.0", "2024-09-27", "0.5", None),
    "20250925": ("0", None, None, "0.25"),
    "20260319": ("0", None, None, "0.25"),
    # Subsequent spot checks; PDF rules unchanged.
    "20241212": ("0.5", "2024-12-13", "0", None),
    "20250320": ("0.25", "2025-03-21", "0", None),
    "20250619_2": ("0", "2025-06-20", None, "0.25"),
}


def run(folder):
    supported = abstained = 0
    for release, values in KEY.items():
        url = f"{ASSETS}/pre_{release}/publications0_en/pre_{release}.en.pdf"
        if release in {"20240926", "20250619_2"}:
            if release == "20250619_2":
                url = url.replace("publications0_en", "publications1_en")
            landing = ORIGIN + f"/en/publications/communication/press-releases-restricted/pre_{release}"
            assert find_assessment_pdf(landing, (folder / f"{release}.html").read_text()) == url
        raw = (folder / f"{release}.pdf").read_bytes()
        out = extract_pdf_decision(url, raw)
        text = _extract_first_page(raw)
        assert out["pdf_sha256"] == sha256(raw).hexdigest()
        assert out["page_text_sha256"] == sha256(text.encode()).hexdigest()
        expected = dict(zip(("policy_rate", "effective_date", "above_threshold_rate",
                             "above_threshold_discount", "threshold_amount"), (*values, None)))
        assert out["fields"].keys() == expected.keys()
        ids = set()
        for key, expected_value in expected.items():
            fld = out["fields"][key]
            if expected_value is None:
                assert fld["status"] == "no_supported_value_in_extracted_text", (release, key, fld)
                assert "value" not in fld and "evidence_id" not in fld
                abstained += 1
                continue
            assert fld["status"] == "supported" and fld["value"] == expected_value, (release, key, fld)
            ids.add(fld["evidence_id"])
            e = out["evidence"][fld["evidence_id"]]
            assert e["url"] == url + "#page=1" and e["page"] == 1
            quote = text[e["start"]:e["end"]]
            assert quote == e["quote"] and e["quote_sha256"] == sha256(quote.encode()).hexdigest()
            supported += 1
        assert ids == set(out["evidence"])
        print(f"{release} {out['pdf_sha256']} {len(json.dumps(out, ensure_ascii=False, separators=(',', ':')).encode()):,} bytes")
    print(f"{supported} supported fields and {abstained} abstentions matched.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    run(parser.parse_args().folder)
