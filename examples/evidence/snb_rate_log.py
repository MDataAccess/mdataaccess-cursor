"""Incrementally build an offline cited SNB rate log from official release URLs."""
import argparse
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path

from snb_pdf_decision import LANDING, PDF, _official
from snb_release_workflow import local_loader, run_release


def record(result, expected_url):
    """Return one compact rate-log row, or refuse incomplete/inconsistent evidence."""
    release = _official(expected_url, LANDING)
    release_date = date.fromisoformat(f"{release[4:8]}-{release[8:10]}-{release[10:12]}").isoformat()
    if (result["release_url"] != expected_url or result["status"] != "decision_found"
            or result.get("medium") not in {"html", "pdf"}):
        raise ValueError("No verified decision for requested release")
    fields, evidence = result["fields"], result["evidence"]

    def citation(field):
        cite = evidence[field["evidence_id"]]
        url = cite["url"]
        if result["medium"] == "pdf":
            if (cite["page"] != 1 or not url.endswith("#page=1")
                    or _official(url.removesuffix("#page=1"), PDF) != release):
                raise ValueError("PDF evidence is not page 1 of the same release")
        elif url != expected_url:
            raise ValueError("HTML citation is not the same release")
        if not isinstance(cite["quote"], str) or not cite["quote"].strip():
            raise ValueError("Missing passage")
        return cite

    rate = fields["policy_rate"]
    try:
        if (rate["status"] != "supported" or rate["unit"] != "percent"
                or not isinstance(rate["value"], str) or not Decimal(rate["value"]).is_finite()):
            raise ValueError("Invalid rate")
    except InvalidOperation as exc:
        raise ValueError("Invalid rate") from exc
    effective = fields["effective_date"]
    effective_date = None
    date_source = None
    if effective["unit"] != "iso_date":
        raise ValueError("Unrecognized date unit")
    if effective["status"] == "supported":
        effective_date = effective["value"]
        if date.fromisoformat(effective_date).isoformat() != effective_date or effective_date < release_date:
            raise ValueError("Invalid effective date")
        date_source = citation(effective)
    elif effective["status"] != "no_supported_value_in_extracted_text" or {"value", "evidence_id"} & effective.keys():
        raise ValueError("Invalid date abstention")
    return {
        "release_date": release_date, "release_url": expected_url, "policy_rate_percent": rate["value"],
        "effective_date": effective_date, "rate_evidence": citation(rate), "date_evidence": date_source,
        "source": result["medium"], "provenance": result["provenance"],
    }


def update_log(existing, incoming, resolve):
    rows = {row["release_url"]: row for row in existing}
    if len(rows) != len(existing):
        raise ValueError("Duplicate URLs in existing ledger")
    outcomes = []
    for url in incoming:
        if url in rows:
            outcomes.append((url, "already_logged"))
            continue
        try:
            rows[url] = record(resolve(url), url)
        except (OSError, ValueError, KeyError, TypeError):
            outcomes.append((url, "needs_review"))
        else:
            outcomes.append((url, "added"))
    return sorted(rows.values(), key=lambda r: (r["release_date"], r["release_url"])), outcomes


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path, help="Folder of saved HTML and PDF snapshots")
    p.add_argument("log", type=Path, help="Read existing JSON from here; print revised log to stdout")
    p.add_argument("release_urls", nargs="+")
    args = p.parse_args()
    existing = json.loads(args.log.read_text()) if args.log.exists() else []
    if isinstance(existing, dict):
        existing = existing["rows"]
    load = local_loader(args.folder)

    def resolve(url):
        slug = _official(url, LANDING).removeprefix("pre_")
        stamp = datetime.fromtimestamp((args.folder / f"{slug}.html").stat().st_mtime, timezone.utc)
        return run_release(url, load, snapshot_at=stamp.isoformat())

    rows, outcomes = update_log(existing, args.release_urls, resolve)
    print(json.dumps({"rows": rows, "outcomes": outcomes}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
