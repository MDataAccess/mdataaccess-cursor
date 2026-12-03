"""Preview Apple Newsroom updates; optionally buy one capped MDataAccess read."""
import argparse
import base64
import json
import re
import shutil
import sqlite3
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError
from urllib.parse import parse_qsl, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

FEED = "https://www.apple.com/newsroom/rss-feed.rss"
READ = "https://api.mdataaccess.com/read"
USDC = "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913"
FEED_LIMIT = 2 * 1024 * 1024
MAX_AGE_SECONDS = 7 * 24 * 60 * 60


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def get(url):
    return build_opener(NoRedirect).open(
        Request(url, headers={"User-Agent": "MDataAccess-Announcement-Watch/1.0"}),
        timeout=20,
    )


def parse_feed(raw):
    # Reject DTDs/entities before parsing. This feed is UTF-8.
    source = raw.decode("utf-8-sig")
    if "<!DOCTYPE" in source.upper() or "<!ENTITY" in source.upper():
        raise ValueError("Unexpected XML declaration")
    root = ET.fromstring(source)
    atom = "{http://www.w3.org/2005/Atom}"
    if root.tag == atom + "feed":
        items = root.findall(atom + "entry")
    else:
        channel = root.find("channel")
        if channel is None:
            raise ValueError("Expected an Atom or RSS feed")
        items = channel.findall("item")
    found = {}
    for item in items:
        if item.tag == atom + "entry":
            links = item.findall(atom + "link")
            link = next((link.get("href", "") for link in links
                         if link.get("rel", "alternate") == "alternate"), "")
            stamp = item.findtext(atom + "published") or item.findtext(atom + "updated", "")
            title = item.findtext(atom + "title", "")
            try:
                timestamp = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            except ValueError:
                continue
        else:
            link = item.findtext("link", "")
            title = item.findtext("title", "")
            try:
                timestamp = parsedate_to_datetime(item.findtext("pubDate", ""))
            except (ValueError, TypeError, OverflowError):
                continue
        u = urlsplit(link.strip())
        if u.scheme != "https" or u.netloc != "www.apple.com" or not re.fullmatch(
            r"/newsroom/[0-9]{4}/[0-9]{2}/[a-zA-Z0-9-]+/?", u.path
        ):
            continue
        if timestamp.tzinfo is None:
            continue
        url = "https://www.apple.com" + u.path.rstrip("/") + "/"
        found.setdefault(url, {
            "url": url, "title": " ".join(title.split())[:250],
            "feed_timestamp": timestamp.astimezone(timezone.utc).isoformat(),
        })
    if not found:
        raise ValueError("No dated Apple Newsroom articles; not establishing a baseline")
    return sorted(found.values(), key=lambda entry: entry["feed_timestamp"], reverse=True)


def fetch_entries():
    with get(FEED) as response:
        raw = response.read(FEED_LIMIT + 1)
    if len(raw) > FEED_LIMIT:
        raise ValueError("RSS feed exceeds the size limit")
    return parse_feed(raw)


def payment_url(article_url):
    return READ + "?" + urlencode({"url": article_url})


def check_offer(url):
    try:
        with get(url):
            raise ValueError("Expected a no-wallet HTTP 402")
    except HTTPError as exc:
        with exc:
            if exc.code != 402:
                raise ValueError("Expected HTTP 402, got " + str(exc.code)) from exc
            header = exc.headers.get("Payment-Required", "")
    challenge = json.loads(base64.b64decode(header + "=" * (-len(header) % 4), validate=True))
    resource = challenge.get("resource", {})
    offered_url, requested_url = urlsplit(resource.get("url", "")), urlsplit(url)
    if (challenge.get("x402Version") != 2
            or offered_url[:3] != requested_url[:3] or offered_url.fragment
            or parse_qsl(offered_url.query, strict_parsing=True)
            != parse_qsl(requested_url.query, strict_parsing=True)):
        raise ValueError("The challenge does not describe this exact read URL")
    # Reject ambiguous offers rather than choosing among different payment terms.
    offers = challenge.get("accepts", [])
    if len(offers) != 1:
        raise ValueError("Expected exactly one payment offer")
    offer = offers[0]
    if (offer.get("scheme"), offer.get("network"), str(offer.get("asset", "")).lower(),
            str(offer.get("amount"))) not in {
                ("exact", "eip155:8453", USDC, "1900"),
                ("exact", "eip155:8453", USDC, "2000"),
            }:
        raise ValueError("Expected a $0.0019 or $0.002 quote in native Base USDC")


def buy(url):
    if sys.platform == "win32":
        raise ValueError("Use WSL for paid runs; native Windows supports the free preview")
    npx = shutil.which("npx")
    if not npx:
        raise ValueError("Install Node.js and configure AgentCash before enabling purchases")
    return subprocess.run(
        [npx, "--no-install", "agentcash@0.17.1", "fetch", url, "--payment-protocol", "x402",
         "--payment-network", "base", "--max-amount", "0.002", "--format", "json",
         "--timeout", "30000"],
        capture_output=True, text=True, timeout=60, check=False,
    )


def run(db, entries, now, paid=False, check=check_offer, purchase=buy):
    db.execute("PRAGMA busy_timeout=5000")
    db.execute("CREATE TABLE IF NOT EXISTS baseline (id INTEGER PRIMARY KEY CHECK(id=1), at TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS baseline_urls (url TEXT PRIMARY KEY)")
    db.execute("CREATE TABLE IF NOT EXISTS attempts (url TEXT PRIMARY KEY, day TEXT UNIQUE, "
               "status TEXT NOT NULL, output TEXT)")
    db.execute("BEGIN IMMEDIATE")
    row = db.execute("SELECT at FROM baseline WHERE id=1").fetchone()
    if row is None:
        db.execute("INSERT INTO baseline VALUES (1, ?)", (now.isoformat(),))
        db.executemany("INSERT OR IGNORE INTO baseline_urls VALUES (?)", ((entry["url"],) for entry in entries))
        db.commit()
        return {"status": "baseline_created", "purchased": False, "feed_entries": len(entries)}
    baseline = datetime.fromisoformat(row[0])
    seen = {row[0] for row in db.execute("SELECT url FROM attempts UNION SELECT url FROM baseline_urls")}
    fresh = [entry for entry in entries if entry["url"] not in seen and
             (published := datetime.fromisoformat(entry["feed_timestamp"])) > baseline and
             0 <= (now - published).total_seconds() <= MAX_AGE_SECONDS]
    if not paid or not fresh:
        db.commit()
        return {"status": "preview", "purchased": False, "new_announcements": fresh}
    day = now.date().isoformat()
    if db.execute("SELECT 1 FROM attempts WHERE day=?", (day,)).fetchone():
        db.commit()
        return {"status": "daily_attempt_limit", "purchased": False, "new_announcements": fresh}
    if db.execute("SELECT 1 FROM attempts WHERE status IN ('pending', 'review')").fetchone():
        db.commit()
        return {"status": "needs_manual_review", "purchased": False, "new_announcements": fresh}
    entry = fresh[0]
    url = payment_url(entry["url"])
    # No purchase occurs here; on failure there is nothing to reconcile.
    check(url)
    db.execute("INSERT INTO attempts VALUES (?, ?, 'pending', NULL)", (entry["url"], day))
    db.commit()  # Durable reservation before invoking a wallet; never auto-retry a reserved URL.
    try:
        response = purchase(url)
        if response.returncode != 0:
            raise ValueError("AgentCash exited " + str(response.returncode))
        result = json.loads(response.stdout)
        if not isinstance(result, dict) or result.get("success") is not True:
            raise ValueError("The client did not report success")
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        db.execute("UPDATE attempts SET status='review', output=? WHERE url=?", (str(exc), entry["url"]))
        db.commit()
        return {"status": "needs_manual_review", "article": entry, "reason": str(exc)}
    db.execute("UPDATE attempts SET status='returned', output=? WHERE url=?",
               (json.dumps(result), entry["url"]))
    db.commit()
    return {"status": "response_returned", "article": entry, "agentcash": result,
            "note": "Check the response data and PAYMENT-RESPONSE receipt before recording a paid call."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", default="apple-announcement-watch.sqlite3",
                        help="persistent local database; always use the same file")
    parser.add_argument("--buy-new", action="store_true",
                        help="authorize up to one $0.002 Base USDC call per UTC day in this state file")
    args = parser.parse_args()
    if args.buy_new and (sys.platform == "win32" or not shutil.which("npx")):
        parser.error("Paid mode requires npx on macOS, Linux, or WSL")
    try:
        entries = fetch_entries()
        with sqlite3.connect(args.state, isolation_level=None) as db:
            result = run(db, entries, datetime.now(timezone.utc), paid=args.buy_new)
    except (OSError, ValueError, ET.ParseError, sqlite3.Error) as exc:
        print(json.dumps({"status": "stopped", "reason": str(exc)}), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["status"] == "needs_manual_review")


if __name__ == "__main__":
    raise SystemExit(main())
