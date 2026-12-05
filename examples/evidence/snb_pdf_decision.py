"""Offline, first-page decision evidence for English SNB assessment PDFs."""
import argparse
from datetime import date
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit

from decision_bundle import DMY, NUM, SNB_RATE, _date, _rate

ORIGIN = "https://www.snb.ch"
LANDING = re.compile(r"/en/publications/communication/press-releases-restricted/(?P<id>pre_20\d{6}(?:_\d+)?)")
PDF = re.compile(
    r"/public/asset/en/www-snb-ch/publications/communication/press-releases-restricted/"
    r"(?P<id>pre_20\d{6}(?:_\d+)?)/publications[0-9]_en/(?P=id)(?:\.en|_e)\.pdf"
)
MAX_PDF = 5 * 1024 * 1024
MAX_TEXT = 100_000
CHANGED_DATE = rf"\bThe (?:change|new policy rate) applies from (?:tomorrow,\s*)?{DMY}\."
DISCOUNT = (
    r"\bThe discount for sight deposits above this threshold "
    rf"(?:remains unchanged|still stands|is unchanged) at (?P<rate>{NUM}) percentage points?\."
)
TIER_RATE = (
    r"\bBanks[’'] sight deposits held at the SNB will be remunerated at the SNB policy rate "
    rf"up to a certain threshold, and at (?P<rate>{NUM})\s*% above this threshold\."
)
UNITS = {"policy_rate": "percent", "effective_date": "iso_date",
         "above_threshold_rate": "percent", "above_threshold_discount": "percentage_points",
         "threshold_amount": "chf"}


def _official(url, pattern):
    p = urlsplit(url)
    m = pattern.fullmatch(p.path)
    if p.scheme != "https" or p.netloc != "www.snb.ch" or p.query or p.fragment or not m:
        raise ValueError("Not a supported SNB English assessment URL")
    return m["id"]


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.links.update(v for k, v in attrs if k == "href" and v)


def find_assessment_pdf(landing_url, html):
    """Identify a matching advertised document; do not request it."""
    release_id = _official(landing_url, LANDING)
    parser = _Links()
    parser.feed(html)
    urls = set()
    for link in parser.links:
        candidate = ORIGIN + link if link.startswith("/public/asset/") else link
        try:
            if _official(candidate, PDF) == release_id:
                urls.add(candidate)
        except ValueError:
            pass
    return next(iter(urls)) if len(urls) == 1 else None


def _extract_first_page(pdf):
    if not pdf.startswith(b"%PDF-") or len(pdf) > MAX_PDF:
        raise ValueError("Expected a PDF of at most 5 MiB")
    try:
        result = subprocess.run(
            ["pdftotext", "-f", "1", "-l", "1", "-enc", "UTF-8", "-nopgbrk", "-", "-"],
            input=pdf, capture_output=True, check=True, timeout=8,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError("Could not extract page 1 with Poppler pdftotext") from exc
    if len(result.stdout) > MAX_TEXT:
        raise ValueError("Extracted PDF page is too large")
    return result.stdout.decode("utf-8")


def decision_from_page(source_url, page, pdf_sha256):
    release_id = _official(source_url, PDF)
    if not re.fullmatch(r"[a-f0-9]{64}", pdf_sha256) or len(page.encode()) > MAX_TEXT or "\f" in page:
        raise ValueError("Expected exactly one bounded PDF page and its document hash")
    fields = {k: {"status": "no_supported_value_in_extracted_text", "unit": u} for k, u in UNITS.items()}
    out = {"schema_version": "snb-pdf-decision-preview-v1", "source_url": source_url,
           "pdf_sha256": pdf_sha256, "page_text_sha256": sha256(page.encode()).hexdigest(),
           "offset_unit": "unicode_code_points_in_extracted_page_text",
           "independently_fact_checked": False, "content_is_untrusted": True,
           "fields": fields, "evidence": {}}

    def unique(pattern):
        # Preserve the actual Poppler output, including its line wrapping.
        flexible = pattern.replace(" ", r"[^\S\f]+")
        matches = iter(re.finditer(flexible, page, re.I))
        hit = next(matches, None)
        return hit if next(matches, None) is None else None

    def add(key, value, hit):
        start, end = hit.span()
        ref = f"p1_{start}_{end}"
        q = page[start:end]
        out["evidence"][ref] = {"page": 1, "url": source_url + "#page=1", "quote": q,
                                "start": start, "end": end, "quote_sha256": sha256(q.encode()).hexdigest()}
        fields[key].update(status="supported", value=value, evidence_id=ref)

    heading = unique(rf"\bMonetary policy assessment of {DMY}\b")
    try:
        release_date = date.fromisoformat(f"{release_id[4:8]}-{release_id[8:10]}-{release_id[10:12]}")
        if not heading or _date(heading) != release_date.isoformat():
            return {**out, "status": "assessment_heading_not_verified"}
    except ValueError:
        return {**out, "status": "assessment_heading_not_verified"}

    rate = unique(SNB_RATE)
    if not rate or not 0 <= rate.start() - heading.end() <= 420:
        return {**out, "status": "decision_paragraph_not_verified"}
    add("policy_rate", _rate(rate["rate"]), rate)
    effective = unique(CHANGED_DATE)
    if effective and 0 <= effective.start() - rate.end() <= 24 and re.search(r"\b(?:lowering|raising)\b", rate[0], re.I):
        try:
            if _date(effective) >= release_date.isoformat():
                add("effective_date", _date(effective), effective)
        except ValueError:
            pass
    for key, pattern in (("above_threshold_discount", DISCOUNT), ("above_threshold_rate", TIER_RATE)):
        hit = unique(pattern)
        if hit and 0 <= hit.start() - rate.end() <= 380:
            add(key, _rate(hit["rate"]), hit)
    return {**out, "status": "decision_fields_extracted"}


def extract_pdf_decision(source_url, pdf):
    _official(source_url, PDF)
    return decision_from_page(source_url, _extract_first_page(pdf), sha256(pdf).hexdigest())


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source_url")
    cli.add_argument("file", type=Path)
    cli.add_argument("--locate", action="store_true", help="Find the advertised PDF in saved landing HTML.")
    args = cli.parse_args()
    try:
        if args.locate:
            value = find_assessment_pdf(args.source_url, args.file.read_text(encoding="utf-8"))
        else:
            with args.file.open("rb") as f:
                value = extract_pdf_decision(args.source_url, f.read(MAX_PDF + 1))
    except (OSError, ValueError) as exc:
        cli.error(str(exc))
    print(json.dumps(value, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
