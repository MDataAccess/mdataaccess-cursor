"""Offline evidence preview for one saved MDataAccess /read response."""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

_MAX_TEXT = 2_000_000
_MAX_PASSAGE = 650
_SEPARATOR = re.compile(r"(?<=[.!?])\s+|\n\s*\n")
_SHAPES = {
    "rate": re.compile(r"\d\s*(?:%|percent\b|basis points?\b)", re.I),
    "timing": re.compile(
        r"\b(?:first|second)\s+half\s+of\s+20\d\d\b|"
        r"\b(?:january|february|march|april|may|june|july|august|september|october|november|december)"
        r"\s+\d{1,2}(?:,\s*|\s+)20\d\d\b", re.I
    ),
}


def _snapshot(response):
    if not isinstance(response, dict) or response.get("provider") != "mdataaccess":
        raise ValueError("Expected a saved MDataAccess read response")
    trust = response.get("trust")
    results = response.get("results")
    if not isinstance(trust, dict) or trust.get("source_type") != "direct_webpage":
        raise ValueError("Expected direct webpage provenance")
    if not isinstance(results, list) or len(results) != 1 or not isinstance(results[0], dict):
        raise ValueError("Expected exactly one read result")
    text = results[0].get("text")
    if not isinstance(text, str) or not text.strip() or len(text) > _MAX_TEXT:
        raise ValueError("Missing or oversized source text")
    url = trust.get("source_url")
    parsed = urlsplit(url) if isinstance(url, str) else None
    if (not parsed or parsed.scheme not in {"http", "https"} or not parsed.hostname
            or parsed.username is not None or parsed.password is not None or results[0].get("url") != url):
        raise ValueError("Source URL is missing, unsafe to display, or inconsistent")
    retrieved_at = trust.get("retrieved_at")
    if not isinstance(retrieved_at, str) or datetime.fromisoformat(retrieved_at).tzinfo is None:
        raise ValueError("Expected a timezone-aware retrieval timestamp")
    content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if trust.get("content_sha256") != content_hash:
        raise ValueError("Source text does not match the read response hash")
    return text, url, retrieved_at, content_hash


def _sentences(text):
    prev = 0
    for sep in _SEPARATOR.finditer(text):
        yield prev, sep.start()
        prev = sep.end()
    yield prev, len(text)


def _passages(text):
    for start, end in _sentences(text):
        if end - start <= _MAX_PASSAGE:
            yield start, end
        else:
            # Flattened HTML can combine navigation and text up to the next period.
            # Recover only self-contained lines; never splice text across long regions.
            i = start
            for line in text[start:end].splitlines(keepends=True):
                yield i, i + len(line)
                i += len(line)


def select_evidence(response, question, anchors, shape):
    """Return one verbatim candidate or abstain; do not infer a claim or fetch a URL."""
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 500:
        raise ValueError("Provide a question of 1–500 characters")
    if shape not in _SHAPES:
        raise ValueError("Expected answer shape: rate or timing")
    if not isinstance(anchors, (list, tuple)) or not 1 <= len(anchors) <= 4:
        raise ValueError("Provide 1–4 literal source anchors")
    patterns = []
    for anchor in anchors:
        if not isinstance(anchor, str) or not 2 <= len(anchor.strip()) <= 80:
            raise ValueError("Each anchor must be 2–80 characters")
        phrase = r"\s+".join(re.escape(w) for w in anchor.split())
        patterns.append(re.compile(r"(?<!\w)" + phrase + r"(?!\w)", re.I))
    text, url, retrieved_at, content_hash = _snapshot(response)
    answer_format = {
        "question": question.strip(),
        "source_url": url,
        "retrieved_at": retrieved_at,
        "content_sha256": content_hash,
        "independently_fact_checked": False,
        "content_is_untrusted": True,
        "citation": None,
    }
    matches = {}
    for start, end in _passages(text):
        raw = text[start:end]
        passage = raw.strip()
        if not 10 <= len(passage) <= _MAX_PASSAGE:
            continue
        if all(pattern.search(passage) for pattern in patterns) and _SHAPES[shape].search(passage):
            start += len(raw) - len(raw.lstrip())
            key = " ".join(passage.casefold().split())
            matches.setdefault(key, (start, passage))
            if len(matches) > 1:
                return {**answer_format, "status": "no_supported_passage", "reason": "multiple_candidates"}
    if not matches:
        return {**answer_format, "status": "no_supported_passage", "reason": "no_literal_match_with_expected_value"}
    start, passage = next(iter(matches.values()))
    return {
        **answer_format,
        "status": "candidate_found",
        "citation": {
            "quote": passage,
            "start": start,
            "end": start + len(passage),
            "offset_unit": "unicode_code_points_in_extracted_text",
            "quote_sha256": hashlib.sha256(passage.encode("utf-8")).hexdigest(),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("read_response", type=Path)
    parser.add_argument("--question", required=True)
    parser.add_argument("--anchor", action="append", required=True, help="Literal phrase; repeat for AND matching.")
    parser.add_argument("--shape", choices=_SHAPES, required=True)
    args = parser.parse_args()
    try:
        if args.read_response.stat().st_size > 12_000_000:
            raise ValueError("Input file exceeds 12 MB")
        response = json.loads(args.read_response.read_text(encoding="utf-8"))
        result = select_evidence(response, args.question, args.anchor, args.shape)
    except (OSError, ValueError, TypeError) as err:
        parser.exit(2, f"Evidence preview: {err}\n")
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
