"""Offline release-link workflow: selected English SNB HTML, then one advertised PDF."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path

from decision_bundle import extract_decision
from snb_pdf_decision import (
    LANDING, MAX_PDF, PDF, UNITS, _official, extract_pdf_decision, find_assessment_pdf,
)

MAX_HTML = 2_000_000
CORE = ("policy_rate", "effective_date")


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.ignored = []
        self.skip = {"script", "style", "template", "noscript", "head", "nav", "footer"}

    def handle_starttag(self, tag, attrs):
        if tag in self.skip:
            self.ignored.append(tag)

    def handle_endtag(self, tag):
        if self.ignored and self.ignored[-1] == tag:
            self.ignored.pop()

    def handle_data(self, data):
        if not self.ignored and data.strip():
            self.parts.append(data.strip())


def extract_html_text(html):
    parser = _Text()
    parser.feed(html)
    return " ".join(" ".join(parser.parts).split())


def run_release(landing_url, load, *, snapshot_at):
    """load(url) returns the bytes of that exact saved URL, or raises OSError.

    No HTTP client or built-in redirect handling; input/output limits and same-release
    link matching do not replace isolated, policy-controlled production retrieval.
    """
    _official(landing_url, LANDING)
    if datetime.fromisoformat(snapshot_at).tzinfo is None:
        raise ValueError("Expected a timezone-aware snapshot timestamp")
    reads = []
    result = {
        "schema_version": "snb-release-preview-v1", "release_url": landing_url,
        "reads": reads, "content_is_untrusted": True, "independently_fact_checked": False,
        "fields": {k: {"status": "no_supported_value_in_extracted_text", "unit": UNITS[k]} for k in CORE},
        "evidence": {},
    }

    def read(url, limit):
        reads.append(url)
        raw = load(url)
        if not isinstance(raw, bytes) or len(raw) > limit:
            raise ValueError("Missing or oversized source bytes")
        return raw

    def found(out, medium):
        fields = {k: out["fields"][k] for k in CORE}
        refs = {f["evidence_id"] for f in fields.values() if "evidence_id" in f}
        evidence = {k: {"url": out["source_url"], **out["evidence"][k]} for k in refs}
        source = {k: out[k] for k in ("offset_unit", "content_sha256", "retrieved_at",
                                     "pdf_sha256", "page_text_sha256") if k in out}
        return {**result, "status": "decision_found", "medium": medium, "fields": fields,
                "evidence": evidence, "provenance": source}

    try:
        html = read(landing_url, MAX_HTML).decode("utf-8")
    except (OSError, ValueError):
        return {**result, "status": "html_unavailable"}

    text = extract_html_text(html)
    if text:
        out = extract_decision({
            "provider": "mdataaccess", "results": [{"url": landing_url, "text": text}],
            "trust": {"source_type": "direct_webpage", "source_url": landing_url,
                      "retrieved_at": snapshot_at, "content_sha256": sha256(text.encode()).hexdigest()},
        })
        if out["fields"]["policy_rate"]["status"] == "supported":
            return found(out, "html")

    pdf_url = find_assessment_pdf(landing_url, html)
    if not pdf_url:
        return {**result, "status": "no_unambiguous_same_release_pdf"}
    try:
        out = extract_pdf_decision(pdf_url, read(pdf_url, MAX_PDF))
    except (OSError, ValueError):
        return {**result, "status": "pdf_unavailable_or_unreadable"}
    if out["fields"]["policy_rate"]["status"] == "supported":
        return found(out, "pdf")
    return {**result, "status": "no_supported_policy_rate"}


def local_loader(folder):
    def load(url):
        pdf = url.endswith(".pdf")
        slug = _official(url, PDF if pdf else LANDING).removeprefix("pre_")
        with (folder / (slug + (".pdf" if pdf else ".html"))).open("rb") as file:
            return file.read((MAX_PDF if pdf else MAX_HTML) + 1)
    return load


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("landing_url")
    p.add_argument("folder", type=Path)
    args = p.parse_args()
    try:
        slug = _official(args.landing_url, LANDING).removeprefix("pre_")
        captured = datetime.fromtimestamp((args.folder / (slug + ".html")).stat().st_mtime, timezone.utc)
        out = run_release(args.landing_url, local_loader(args.folder), snapshot_at=captured.isoformat())
    except (OSError, ValueError) as exc:
        p.error(str(exc))
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
