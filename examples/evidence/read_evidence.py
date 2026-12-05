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
_MONTH = (
    r"january|february|march|april|may|june|july|august|september|october|november|december"
)
_SHAPES = {
    "rate": re.compile(r"\d\s*(?:%|percentage\s+points?\b|percent\b|basis\s+points?\b)", re.I),
    "timing": re.compile(
        rf"\b(?:first|second)\s+half\s+of\s+20\d\d\b|"
        rf"\b(?:{_MONTH})\s+\d{{1,2}}(?:,\s*|\s+)20\d\d\b|"
        rf"\b(?:[1-9]|[12]\d|3[01])\s+(?:{_MONTH})\s+20\d\d\b", re.I
    ),
}
_EFFECTIVE = re.compile(r"\b(?:effective|with effect from|applies from|takes? effect)\b", re.I)
_CHANGE = re.compile(
    r"\b(?:is (?:lowering|raising)|decided to (?:lower|raise|increase|decrease)|"
    r"will be (?:lowered|raised|decreased|increased))\b", re.I
)
_STOP = frozenset(("what was were is when did does the a an for of to on in after before at by its as new "
                   "revised reported projected take effect target cut rate interest size paid level").split())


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


def select_evidence(response, question, anchors, shape, *, context=None):
    """Return one verbatim candidate or abstain; do not infer a claim or fetch a URL."""
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 500:
        raise ValueError("Provide a question of 1–500 characters")
    if context not in (None, "effective", "decision_change"):
        raise ValueError("Unknown evidence context")
    context_pattern = {"effective": _EFFECTIVE, "decision_change": _CHANGE}.get(context)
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
        if (all(pattern.search(passage) for pattern in patterns) and _SHAPES[shape].search(passage)
                and (context_pattern is None or context_pattern.search(passage))):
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


def _literal_anchor(question):
    groups = [[]]
    for word in re.findall(r"\w+", question.casefold()):
        if word in _STOP:
            if groups[-1]:
                groups.append([])
        else:
            groups[-1].append(word)
    return " ".join(max(groups, key=len)[:4])


_BOJ_STATEMENT_PATH = re.compile(r"/en/mopo/mpmdeci/state_20\d{2}/k\d{6}a\.htm")
_BOJ_DECIDED = re.compile(
    r"\bthe\s+Policy\s+Board\s+of\s+the\s+Bank\s+of\s+Japan\s+decided\b"
    r"[^.!?:]{0,250}\bguideline\s+for\s+money\s+market\s+operations\b[^.!?:]{0,100}:",
    re.I,
)
_BOJ_VOTE_NOTE = re.compile(r"\bVoting\s+for\s+the\s+(?:action|decision)\s*:", re.I)
_BOJ_ADOPTED_RATE = re.compile(
    r"(?m)^The\s+Bank\s+will\s+encourage\s+the\s+uncollateralized\s+overnight\s+call\s+rate"
    r"\s+to\s+remain\s+at\s+around\s+\d+(?:\.\d+)?\s*(?:percent|%)\.", re.I
)
_BOJ_TARGET = re.compile(
    r"\b(?:uncollateralized overnight call rate|uncollateralized interbank overnight|"
    r"unsecured overnight interbank|uncollateralized overnight interbank)\b"
)
_NON_ADOPTED_QUESTION = re.compile(
    r"\b(?:dissent\w*|reject\w*|alternat\w*|propos\w*|defeat\w*|hypothetic\w*|"
    r"forecast\w*|rais\w*|cut\w*|previous\w*|prior|compare|difference)\b"
)


def _boj_adopted_evidence(text, url, retrieved, sha, question, normalized_question):
    result = {
        "question": question.strip(),
        "source_url": url,
        "retrieved_at": retrieved,
        "content_sha256": sha,
        "independently_fact_checked": False,
        "content_is_untrusted": True,
        "citation": None,
        "status": "no_supported_passage",
    }
    if _NON_ADOPTED_QUESTION.search(normalized_question):
        return {**result, "reason": "question_outside_adopted_guidance_scope"}

    starts = list(_BOJ_DECIDED.finditer(text))
    if len(starts) != 1:
        return {**result, "reason": "adopted_section_not_identified"}
    start = starts[0].end()
    note = _BOJ_VOTE_NOTE.search(text, start)
    if not note and re.search(r"\bby a unanimous vote\b", starts[0].group(), re.I):
        # Some unanimous policy decisions have an attendance note instead.
        note = re.compile(r"\bPolicy Board members present\s*:", re.I).search(text, start)
    if not note:
        return {**result, "reason": "vote_note_boundary_missing"}
    # The official adopted sentence immediately follows the decision marker.
    # A limited window cannot fall through to a later proposal or a second section.
    end = min(note.start(), start + 420)
    found = list(_BOJ_ADOPTED_RATE.finditer(text, start, end))
    if len(found) != 1:
        return {**result, "reason": "adopted_guidance_not_unique"}
    hit = found[0]
    quote = text[hit.start():hit.end()]
    return {
        **result,
        "status": "candidate_found",
        "citation": {
            "quote": quote,
            "start": hit.start(),
            "end": hit.end(),
            "offset_unit": "unicode_code_points_in_extracted_text",
            "quote_sha256": hashlib.sha256(quote.encode("utf-8")).hexdigest(),
            "role": "adopted_guidance",
        },
    }


_FOMC_STATEMENT_PATH = re.compile(r"/newsevents/pressreleases/monetary20\d{6}a\.htm")
_FOMC_TARGET_QUESTION = re.compile(
    r"(?:what (?:is|was) the (?:(?:adopted|new) )?target range for the federal funds rate|"
    r"what federal funds rate target range did the (?:fed|fomc|committee) (?:set|adopt|announce)|"
    r"which range for the federal funds rate did the (?:fed|fomc|committee) adopt|"
    r"where did the fed (?:keep|set) its policy rate band|what policy rate band did the fed set)"
)
_FOMC_VALUE = r"\d+(?:/\d+|[.\-‑]\d+(?:/\d+)?|\s+\d+/\d+)?"
_FOMC_DECISION = re.compile(
    r"\bthe\s+committee\s+decided\s+to\s+(?:maintain|keep|raise|lower)\s+the\s+target"
    r"\s+range\s+for\s+the\s+federal\s+funds\s+rate"
    rf"\s+(?:at|(?:(?:by\s+{_FOMC_VALUE}\s+percentage\s+points?)\s+)?to)"
    rf"\s+{_FOMC_VALUE}\s+to\s+{_FOMC_VALUE}\s+percent(?=[,.]|\s|$)",
    re.I,
)


def _fomc_target_evidence(page, url, retrieved, sha, question, normalized, shape):
    result = {
        "question": question.strip(), "source_url": url, "retrieved_at": retrieved,
        "content_sha256": sha, "independently_fact_checked": False, "content_is_untrusted": True,
        "citation": None, "status": "no_supported_passage",
    }
    if shape != "rate" or not _FOMC_TARGET_QUESTION.fullmatch(normalized):
        return {**result, "reason": "question_outside_fomc_target_scope"}
    found = list(_FOMC_DECISION.finditer(page))
    if len(found) != 1:
        return {**result, "reason": "fomc_decision_not_unique"}
    h = found[0]
    # Reject mentions embedded in other clauses, such as accounts of a prior decision.
    line_start = page.rfind("\n", 0, h.start()) + 1
    prefix = page[line_start:h.start()].strip().casefold()
    if prefix not in (
        "", "in support of its goals,",
        "in support of its goals and in light of the shift in the balance of risks,",
    ):
        return {**result, "reason": "fomc_decision_boundary_not_identified"}
    quote = h.group()
    return {
        **result,
        "status": "candidate_found",
        "citation": {
            "quote": quote, "start": h.start(), "end": h.end(),
            "offset_unit": "unicode_code_points_in_extracted_text",
            "quote_sha256": hashlib.sha256(quote.encode("utf-8")).hexdigest(),
            "role": "adopted_target_range",
        },
    }


_NEXT_DECISION = re.compile(r"\b(?:next|upcoming|following) (?:policy )?(?:meeting|decision)\b")
_SNB_HOLD_QUESTION = re.compile(
    r"(?:what (?:is|was) the snb policy rate|"
    r"what (?:interest|policy) rate did the swiss national bank decide to keep)"
)
_SNB_HOLD_DECISION = re.compile(
    r"(?m)^The Swiss National Bank is leaving the SNB policy rate unchanged at "
    r"\d+(?:\.\d+)?%\.", re.I
)


def select_question_evidence(response, question, shape=None):
    """Infer conservative literal anchors for a small set of known release questions."""
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 500:
        raise ValueError("Provide a question of 1–500 characters")
    page, url, retrieved, sha = _snapshot(response)
    parsed = urlsplit(url)
    host = parsed.hostname
    text = " ".join(re.findall(r"\w+", question.casefold()))
    shape = shape or ("timing" if text.startswith(("when ", "on what date ")) else "rate")
    def abstain(reason):
        return {
            "question": question.strip(), "source_url": url, "retrieved_at": retrieved,
            "content_sha256": sha, "citation": None, "status": "no_supported_passage",
            "reason": reason, "independently_fact_checked": False, "content_is_untrusted": True,
        }
    bank_hosts = {"www.federalreserve.gov", "www.boj.or.jp", "www.ecb.europa.eu", "www.snb.ch"}
    if host in bank_hosts and _NEXT_DECISION.search(text):
        return abstain("future_policy_decision_outside_scope")
    if (parsed.scheme == "https" and host == "www.snb.ch" and shape == "rate"
            and parsed.path.startswith("/en/publications/communication/press-releases-restricted/")
            and _SNB_HOLD_QUESTION.fullmatch(text)):
        matches = list(_SNB_HOLD_DECISION.finditer(page))
        if len(matches) == 1:
            m = matches[0]
            quote = m.group()
            return {**abstain(None), "status": "candidate_found", "citation": {
                "quote": quote, "start": m.start(), "end": m.end(),
                "offset_unit": "unicode_code_points_in_extracted_text",
                "quote_sha256": hashlib.sha256(quote.encode("utf-8")).hexdigest(),
                "role": "adopted_policy_rate",
            }}
        if matches:
            return abstain("snb_policy_rate_not_unique")
    if (parsed.scheme == "https" and host == "www.federalreserve.gov"
            and _FOMC_STATEMENT_PATH.fullmatch(parsed.path)):
        return _fomc_target_evidence(page, url, retrieved, sha, question, text, shape)
    if (shape == "rate" and parsed.scheme == "https" and host == "www.boj.or.jp"
            and _BOJ_STATEMENT_PATH.fullmatch(parsed.path) and _BOJ_TARGET.search(text)):
        return _boj_adopted_evidence(page, url, retrieved, sha, question, text)
    context = None
    anchors = [_literal_anchor(question)]
    effective = shape == "timing" and re.search(r"\b(?:take effect|effective|apply|applies)\b", text)
    if host == "www.boj.or.jp" and shape == "rate" and re.search(
        r"\b(?:uncollateralized interbank overnight|unsecured overnight interbank|"
        r"uncollateralized overnight interbank)\b", text
    ):
        anchors = ["uncollateralized overnight call rate"]
    elif host == "www.ecb.europa.eu" and effective and re.search(
        r"\b(?:key ecb interest rates|key interest rates|key ecb rates|ecb interest rate changes)\b", text
    ):
        anchors = ["deposit facility", "main refinancing operations", "marginal lending facility"]
        context = "effective"
    elif host == "www.snb.ch":
        if effective and "policy rate" in text:
            anchors = ["policy rate"]
            context = "effective"
        elif shape == "rate" and "policy rate" in text and re.search(
            r"\b(?:after the cut|after the increase|after the hike|new policy rate)\b", text
        ):
            anchors = ["snb policy rate"]
            context = "decision_change"
    if not anchors[0]:
        _, source, retrieved, sha = _snapshot(response)
        return {
            "question": question.strip(), "source_url": source, "retrieved_at": retrieved,
            "content_sha256": sha, "citation": None, "status": "no_supported_passage",
            "reason": "no_safe_anchor", "independently_fact_checked": False, "content_is_untrusted": True,
        }
    return select_evidence(response, question, anchors, shape, context=context)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("read_response", type=Path)
    parser.add_argument("--question", required=True)
    parser.add_argument("--anchor", action="append", help="Literal phrase; repeat for AND matching. Omit for inferred anchors.")
    parser.add_argument("--shape", choices=_SHAPES)
    args = parser.parse_args()
    try:
        if args.read_response.stat().st_size > 12_000_000:
            raise ValueError("Input file exceeds 12 MB")
        response = json.loads(args.read_response.read_text(encoding="utf-8"))
        if args.anchor:
            if not args.shape:
                raise ValueError('Explicit anchors require --shape')
            result = select_evidence(response, args.question, args.anchor, args.shape)
        else:
            result = select_question_evidence(response, args.question, args.shape)
    except (OSError, ValueError, TypeError) as err:
        parser.exit(2, f"Evidence preview: {err}\n")
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
