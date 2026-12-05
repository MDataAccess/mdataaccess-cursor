"""Free one-shot SNB policy-rate watcher. No scheduler, wallet, or telemetry."""
import argparse
from datetime import date, datetime, timezone
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.request import HTTPRedirectHandler, Request, build_opener

from decision_bundle import DMY, _date
from snb_pdf_decision import LANDING, MAX_PDF, ORIGIN, PDF, _official
from snb_rate_log import update_log
from snb_release_workflow import MAX_HTML, run_release

INDEX = ORIGIN + "/en/the-snb/mandates-goals/monetary-policy/decisions"
STATE = "snb-watch-ledger-v1"
MAX_LEDGER = 4_000_000


class _AssessmentLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.href = None
        self.label = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.label = []

    def handle_data(self, text):
        if self.href:
            self.label.append(text)

    def handle_endtag(self, tag):
        if tag == "a" and self.href:
            self.links.append((self.href, " ".join(" ".join(self.label).split())))
            self.href = None


def _url_date(url):
    slug = _official(url, LANDING)
    return date.fromisoformat(f"{slug[4:8]}-{slug[8:10]}-{slug[10:12]}")


def assessment_links(html, today):
    parser = _AssessmentLinks()
    parser.feed(html)
    links = set()
    for href, label in parser.links:
        url = ORIGIN + href if href.startswith("/en/") else href
        title = re.fullmatch(rf"Monetary policy assessment of {DMY}", label, re.I)
        if not title:
            continue
        try:
            published = _url_date(url)
            if published <= today and _date(title) == published.isoformat():
                links.add((published, url))
        except ValueError:
            continue
    return sorted(links)


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_official(url, *, allow_pdf=False):
    """Read only the fixed public index or an allowlisted SNB release/asset."""
    is_pdf = url.endswith(".pdf")
    if url != INDEX:
        _official(url, PDF if is_pdf else LANDING)
    if is_pdf and not allow_pdf:
        raise ValueError("PDF fallback is disabled (use --allow-pdf to opt in)")
    kind, limit = ("application/pdf", MAX_PDF) if is_pdf else ("text/html", MAX_HTML)
    opener = build_opener(_NoRedirect())
    req = Request(url, headers={"User-Agent": "MDataAccess-SNB-Watcher/0.1", "Accept": kind})
    with opener.open(req, timeout=8) as response:
        if response.geturl() != url or response.headers.get_content_type() != kind:
            raise ValueError("Unexpected response URL or content type")
        raw = response.read(limit + 1)
        if not raw or len(raw) > limit:
            raise ValueError("Empty or oversized response")
        return raw


def load_state(path):
    try:
        with path.open("rb") as file:
            data = file.read(MAX_LEDGER + 1)
    except FileNotFoundError:
        return []
    if len(data) > MAX_LEDGER:
        raise ValueError("Ledger too large")
    obj = json.loads(data)
    if not isinstance(obj, dict) or obj.get("schema") != STATE or not isinstance(obj.get("rows"), list):
        raise ValueError("Invalid watcher ledger")
    rows = obj["rows"]
    seen = set()
    for row in rows:
        if (not isinstance(row, dict) or not isinstance(row.get("release_url"), str)
                or row["release_url"] in seen or _url_date(row["release_url"]).isoformat() != row.get("release_date")):
            raise ValueError("Invalid watcher ledger row")
        seen.add(row["release_url"])
    return rows


def save_state(path, rows):
    path = path.absolute()
    data = (json.dumps({"schema": STATE, "rows": rows}, ensure_ascii=False, indent=2) + "\n").encode()
    if len(data) > MAX_LEDGER:
        raise ValueError("Ledger too large")
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".snb-", delete=False) as temp:
        filename = Path(temp.name)
        try:
            temp.write(data)
            temp.flush()
            os.fsync(temp.fileno())
        except BaseException:
            temp.close()
            filename.unlink(missing_ok=True)
            raise
    try:
        os.replace(filename, path)
    finally:
        filename.unlink(missing_ok=True)


def check_once(state_path, fetch, *, now):
    if now.tzinfo is None:
        raise ValueError("Observation clock must have a timezone")
    rows = load_state(state_path)
    requests = []

    def load(url):
        requests.append(url)
        return fetch(url)

    links = assessment_links(load(INDEX).decode("utf-8"), now.date())
    if not links:
        raise ValueError("No eligible English assessments found in the official index")
    latest_logged = max((r["release_date"] for r in rows), default=None)
    if latest_logged and links[-1][0].isoformat() < latest_logged:
        return {"status": "needs_review", "reason": "index_older_than_ledger", "requests": requests}
    eligible = [(d, url) for d, url in links if latest_logged is None or d.isoformat() > latest_logged]
    if not eligible:
        return {"status": "unchanged", "last_release_date": latest_logged, "requests": requests}
    target_date = eligible[-1 if latest_logged is None else 0][0]
    targets = [u for d, u in eligible if d == target_date]
    if len(targets) != 1:
        return {"status": "needs_review", "reason": "multiple_links_for_release_date", "requests": requests}

    url = targets[0]
    preview = run_release(url, load, snapshot_at=now.isoformat())
    revised, outcomes = update_log(rows, [url], lambda _: preview)
    if outcomes[0][1] != "added":
        return {"status": "needs_review", "reason": preview["status"], "release_url": url, "requests": requests}
    save_state(state_path, revised)
    return {"status": "added", "release": revised[-1], "requests": requests,
            "newer_releases_still_indexed": len({d for d, _ in eligible if d > target_date})}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--state", type=Path, default=Path("snb-watch-ledger.json"))
    p.add_argument("--allow-pdf", action="store_true", help="Opt into local parsing of the advertised official PDF.")
    args = p.parse_args()
    try:
        out = check_once(args.state, lambda u: fetch_official(u, allow_pdf=args.allow_pdf),
                         now=datetime.now(timezone.utc))
    except (OSError, ValueError) as exc:
        out = {"status": "needs_review", "reason": str(exc)}
    if (not args.allow_pdf and out.get("reason") == "pdf_unavailable_or_unreadable"
            and out.get("requests") and out["requests"][-1].endswith(".pdf")):
        out["reason"] = "pdf_opt_in_required"
    print(json.dumps(out, ensure_ascii=False, indent=2))
    raise SystemExit(2 if out["status"] == "needs_review" else 0)


if __name__ == "__main__":
    main()
