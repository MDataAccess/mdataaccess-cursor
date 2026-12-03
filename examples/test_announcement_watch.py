import base64
import json
import sqlite3
import subprocess
import unittest
from datetime import datetime, timedelta, timezone
from email.message import Message
from urllib.error import HTTPError
from unittest.mock import Mock, patch

import announcement_watch as watch


class WatchTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:", isolation_level=None)
        self.addCleanup(self.db.close)
        self.t0 = datetime(2026, 12, 1, 8, tzinfo=timezone.utc)
        self.day = self.t0 + timedelta(hours=1)
        self.old = self.entry("old-release", self.t0 - timedelta(days=1))
        self.new = self.entry("new-release", self.t0 + timedelta(minutes=1))
        self.other = self.entry("another-release", self.t0 + timedelta(minutes=2))
        self.check = Mock()
        self.purchase = Mock(return_value=subprocess.CompletedProcess([], 0, '{"success":true}', ""))

    def entry(self, name, stamp):
        return {"url": f"https://www.apple.com/newsroom/2026/12/{name}/",
                "title": name, "feed_timestamp": stamp.isoformat()}

    def run_watch(self, entries, now, paid=False):
        return watch.run(self.db, entries, now, paid=paid, check=self.check, purchase=self.purchase)

    def test_first_run_and_default_preview_do_not_pay(self):
        self.assertEqual(self.run_watch([self.old], self.t0, True)["status"], "baseline_created")
        self.assertEqual(self.run_watch([self.new], self.day)["new_announcements"], [self.new])
        self.check.assert_not_called()
        self.purchase.assert_not_called()

    def test_revised_baseline_url_is_not_new(self):
        self.run_watch([self.old], self.t0)
        edited = {**self.old, "feed_timestamp": self.new["feed_timestamp"]}
        self.assertEqual(self.run_watch([edited], self.day, True)["new_announcements"], [])
        self.purchase.assert_not_called()

    def test_daily_cap_and_no_rebuy(self):
        self.run_watch([self.old], self.t0)
        self.assertEqual(self.run_watch([self.new], self.day, True)["status"], "response_returned")
        self.assertEqual(self.run_watch([self.other], self.day, True)["status"], "daily_attempt_limit")
        tomorrow = self.day + timedelta(days=1)
        self.assertEqual(self.run_watch([self.new], tomorrow, True)["new_announcements"], [])
        self.purchase.assert_called_once_with(watch.payment_url(self.new["url"]))

    def test_timeout_pauses_future_purchases(self):
        self.run_watch([self.old], self.t0)
        self.purchase.side_effect = subprocess.TimeoutExpired("fetch", 60)
        self.assertEqual(self.run_watch([self.new], self.day, True)["status"], "needs_manual_review")
        self.assertEqual(self.run_watch([self.other], self.day + timedelta(days=1), True)["status"],
                         "needs_manual_review")
        self.purchase.assert_called_once()

    def test_offer_failure_does_not_invoke_wallet(self):
        self.run_watch([self.old], self.t0)
        self.check.side_effect = ValueError("price mismatch")
        with self.assertRaises(ValueError):
            self.run_watch([self.new], self.day, True)
        self.purchase.assert_not_called()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0], 0)
        self.db.rollback()

    def test_quote_accepts_equivalent_encoding_but_not_changed_terms(self):
        url = watch.payment_url(self.new["url"])
        def challenge(amount, resource):
            h = Message()
            h["Payment-Required"] = base64.b64encode(json.dumps({
                "x402Version": 2, "resource": {"url": resource}, "accepts": [{
                    "scheme": "exact", "network": "eip155:8453",
                    "asset": watch.USDC, "amount": amount,
                }]
            }).encode()).decode()
            return HTTPError(url, 402, "Payment Required", h, None)
        with patch.object(watch, "get", side_effect=challenge("2000", url.replace("%2F", "%2f"))):
            watch.check_offer(url)
        with patch.object(watch, "get", side_effect=challenge("1900", url)):
            watch.check_offer(url)
        for amount, resource in [("0", url), ("2001", url), ("3000", url), ("2000", url + "&url=wrong")]:
            with patch.object(watch, "get", side_effect=challenge(amount, resource)):
                with self.assertRaises(ValueError):
                    watch.check_offer(url)

    def test_atom_parse_and_canonical_deduplication(self):
        u = self.new["url"]
        xml = f"""<feed xmlns="http://www.w3.org/2005/Atom">
        <entry><title>One</title><link href="{u}"/><updated>2026-12-01T08:01:00Z</updated></entry>
        <entry><title>Alias</title><link href="{u}?source=feed"/><updated>2026-12-01T08:01:00Z</updated></entry>
        <entry><title>Other hostname</title><link href="{u.replace('www.apple.com', 'www.apple.com.evil.test')}"/>
          <updated>2026-12-01T08:01:00Z</updated></entry></feed>"""
        entries = watch.parse_feed(xml.encode())
        self.assertEqual([(e["title"], e["url"]) for e in entries], [("One", u)])
        with self.assertRaises(ValueError):
            watch.parse_feed(b'<!DOCTYPE feed><feed/>')

    @patch.object(watch.subprocess, "run")
    @patch.object(watch.shutil, "which", return_value="/usr/bin/npx")
    def test_buyer_command_sets_exact_limits(self, _, command):
        watch.buy(watch.payment_url(self.new["url"]))
        args = command.call_args.args[0]
        self.assertIn("agentcash@0.17.1", args)
        self.assertEqual(args[args.index("--max-amount") + 1], "0.002")
        self.assertEqual(args[args.index("--payment-network") + 1], "base")
        self.assertEqual(args[args.index("--payment-protocol") + 1], "x402")


if __name__ == "__main__":
    unittest.main()
