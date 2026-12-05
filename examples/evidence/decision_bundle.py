"""Offline experiment: extract typed decision fields from one saved /read response."""
import argparse
from datetime import date
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from read_evidence import _snapshot, _boj_adopted_evidence, _FOMC_DECISION, _FOMC_VALUE

OFFSET = "unicode_code_points_in_extracted_text"
NUM = r"[-−]?\d+(?:\.\d+)?"
MONTHS = ("january february march april may june july august september october november december").split()
MONTH = "|".join(MONTHS)
DMY = rf"(?P<d>\d{{1,2}})\s+(?P<m>{MONTH})\s+(?P<y>20\d{{2}})"
MDY = rf"(?P<m>{MONTH})\s+(?P<d>\d{{1,2}}),\s+(?P<y>20\d{{2}})"
PROFILES = {
    "fed": ("www.federalreserve.gov", r"/newsevents/pressreleases/monetary20\d{6}a\.htm",
            {"target_range": "percent", "effective_date": "iso_date"}),
    "ecb": ("www.ecb.europa.eu", r"/press/pr/date/20\d{2}/html/ecb\.mp\d{6}~[0-9a-f]+\.en\.html",
            {"deposit_rate": "percent", "refinancing_rate": "percent", "marginal_lending_rate": "percent",
             "effective_date": "iso_date"}),
    "snb": ("www.snb.ch", r"/en/publications/communication/press-releases-restricted/pre_20\d{6}(?:_\d+)?",
            {"policy_rate": "percent", "effective_date": "iso_date",
             "above_threshold_discount": "percentage_points", "threshold_amount": "chf"}),
    "boj": ("www.boj.or.jp", r"/en/mopo/mpmdeci/state_20\d{2}/k\d{6}a\.htm",
            {"overnight_call_target": "percent", "effective_date": "iso_date", "next_meeting_target": "percent"}),
}
ECB = (
    r"\bthe interest rates on the deposit facility,\s+(?:the )?main refinancing operations "
    r"and (?:the )?marginal lending facility (?:will (?:remain unchanged at|be (?:decreased|increased|set) to)"
    r"|remain unchanged at)\s+"
    rf"(?P<deposit>{NUM})\s*%,\s*(?P<refi>{NUM})\s*%\s+and\s+(?P<lending>{NUM})\s*%"
    rf"\s+respectively(?:,\s+with effect from\s+{DMY})?\."
)
SNB_RATE = (
    r"\bthe Swiss National Bank is (?:(?:lowering|raising) the SNB policy rate "
    rf"(?:by {NUM} percentage points? )?to|leaving the SNB policy rate unchanged at) (?P<rate>{NUM})\s*%\."
)
SNB_DATE = rf"\bThe new policy rate applies from (?:tomorrow,\s*)?{DMY}\."
SNB_DISCOUNT = rf"\bThe discount for sight deposits above this threshold remains unchanged at (?P<rate>{NUM}) percentage points?\."
BOJ_DATE = rf"\bThe new guideline for money market operations will be effective from {MDY}\."


def _rate(value):
    """Return an exact decimal string, including mixed fractions like 4-1/2."""
    value = value.replace("−", "-").replace("‑", "-")
    mixed = re.fullmatch(r"(\d+)[ -](\d+/\d+)", value)
    if mixed:
        fraction = int(mixed[1]) + Fraction(mixed[2])
    elif "/" in value:
        fraction = Fraction(value)
    else:
        return format(Decimal(value), "f")
    for places in range(13):
        whole, remainder = divmod(fraction.numerator * 10**places, fraction.denominator)
        if not remainder:
            sign = "-" if whole < 0 else ""
            digits = str(abs(whole)).zfill(places + 1)
            return sign + (digits[:-places] + "." + digits[-places:] if places else digits)
    raise ValueError("Unsupported precision for policy rate")


def _date(match):
    return date(int(match["y"]), MONTHS.index(match["m"].lower()) + 1, int(match["d"])).isoformat()


def extract_decision(response):
    page, url, retrieved, digest = _snapshot(response)
    parsed = urlsplit(url)
    bank = next((key for key, (host, path, _) in PROFILES.items()
                 if parsed.scheme == "https" and parsed.netloc == host
                 and re.fullmatch(path, parsed.path)), None)
    if not bank:
        raise ValueError("Not a supported official policy statement URL")
    fields = {key: {"status": "no_supported_value_in_extracted_text", "unit": unit}
              for key, unit in PROFILES[bank][2].items()}
    evidence = {}

    def add(key, value, start, end, **metadata):
        ref = f"p{start}_{end}"
        quote = page[start:end]
        evidence[ref] = {"quote": quote, "start": start, "end": end,
                         "quote_sha256": sha256(quote.encode()).hexdigest()}
        fields[key].update(status="supported", value=value, evidence_id=ref, **metadata)

    def unique(pattern):
        # Refuse competing snippets rather than silently choosing the first.
        matches = iter(re.finditer(pattern, page, re.I))
        first = next(matches, None)
        return first if next(matches, None) is None else None

    def add_date(m):
        if m and m["y"]:
            try:
                value = _date(m)
            except ValueError:
                return
            add("effective_date", value, *m.span())

    if bank == "fed":
        m = unique(_FOMC_DECISION.pattern)
        if m:
            pair = re.search(rf"({_FOMC_VALUE})\s+to\s+({_FOMC_VALUE})\s+percent$", m.group(), re.I)
            if pair:
                try:
                    lo, hi = map(_rate, pair.groups())
                    if Decimal(lo) <= Decimal(hi):
                        add("target_range", {"lower": lo, "upper": hi}, *m.span())
                except (ValueError, ZeroDivisionError):
                    pass
    elif bank == "ecb":
        m = unique(ECB)
        if m:
            for key, group in (("deposit_rate", "deposit"), ("refinancing_rate", "refi"),
                               ("marginal_lending_rate", "lending")):
                add(key, _rate(m[group]), *m.span())
            add_date(m)
    elif bank == "snb":
        m = unique(SNB_RATE)
        if m:
            add("policy_rate", _rate(m["rate"]), *m.span())
            effective = unique(SNB_DATE)
            if effective and 0 <= effective.start() - m.end() <= 120:
                add_date(effective)
        m = unique(SNB_DISCOUNT)
        if m:
            add("above_threshold_discount", _rate(m["rate"]), *m.span())
    else:
        question = "What was the uncollateralized overnight call rate target?"
        hit = _boj_adopted_evidence(page, url, retrieved, digest, question, question.lower())["citation"]
        if hit:
            value = re.search(rf"around\s+({NUM})\s*(?:percent|%)", hit["quote"], re.I)
            if value:
                add("overnight_call_target", _rate(value[1]), hit["start"], hit["end"], approximate=True)
                add_date(unique(BOJ_DATE))

    return {"schema_version": "decision-preview-v1", "bank": bank, "source_url": url,
            "retrieved_at": retrieved, "content_sha256": digest,
            "offset_unit": OFFSET, "content_is_untrusted": True, "independently_fact_checked": False,
            "fields": fields, "evidence": evidence}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    try:
        result = extract_decision(json.loads(args.snapshot.read_text(encoding="utf-8")))
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
