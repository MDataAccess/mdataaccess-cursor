"""Regression tests for scoped official statement citation candidates."""
from hashlib import sha256
import unittest
from read_evidence import select_question_evidence

def snapshot(url, text):
    return {"provider": "mdataaccess", "results": [{"url": url, "text": text}],
            "trust": {"source_url": url, "retrieved_at": "2026-12-05T00:00:00+00:00",
                      "source_type": "direct_webpage", "content_sha256": sha256(text.encode()).hexdigest()}}

class CentralBankDecisions(unittest.TestCase):
    def test_future_rate_is_not_current_rate(self):
        url = "https://www.ecb.europa.eu/press/pr/date/2025/html/example.html"
        text = "The rate on the deposit facility is 2.00%."
        for interval in ("next meeting", "upcoming meeting", "following policy meeting"):
            with self.subTest(interval=interval):
                self.assertIsNone(select_question_evidence(
                    snapshot(url, text), f"What deposit facility rate did the ECB promise for its {interval}?")["citation"])

    def test_hold_rate_uses_statement_not_title(self):
        url = "https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_example"
        chosen = "The Swiss National Bank is leaving the SNB policy rate unchanged at 0%."
        page = "Header: SNB policy rate unchanged at 0%\n" + chosen
        hit = select_question_evidence(snapshot(url, page), "What was the SNB policy rate?")["citation"]
        self.assertEqual(hit["quote"], chosen)
        self.assertEqual(page[hit["start"]:hit["end"]], chosen)

    def test_unanimous_boj_can_have_attendance_boundary(self):
        url = "https://www.boj.or.jp/en/mopo/mpmdeci/state_2025/k250501a.htm"
        header = ("The Policy Board of the Bank of Japan decided, by a unanimous vote, "
                  "to set the following guideline for money market operations:")
        quote = "The Bank will encourage the uncollateralized overnight call rate to remain at around 0.5 percent."
        q = "What was the unsecured overnight interbank rate target?"
        accepted = select_question_evidence(snapshot(url, header+"\n"+quote+"\nPolicy Board members present:"), q)
        self.assertEqual(accepted["citation"]["quote"], quote)
        self.assertIsNone(select_question_evidence(snapshot(url, header+"\n"+quote), q)["citation"])
        self.assertIsNone(select_question_evidence(snapshot(url, header.replace("a unanimous vote","a majority vote")+"\n"+quote+"\nPolicy Board members present:"), q)["citation"])

    def test_fed_adopted_alias_not_dissent(self):
        url = "https://www.federalreserve.gov/newsevents/pressreleases/monetary20250917a.htm"
        quote = "The Committee decided to lower the target range for the federal funds rate by 1/4 percentage point to 4 to 4-1/4 percent"
        resp = snapshot(url, quote+".")
        self.assertEqual(select_question_evidence(resp, "Which range for the federal funds rate did the FOMC adopt?")["citation"]["quote"], quote)
        self.assertIsNone(select_question_evidence(resp, "Which range for the federal funds rate did a dissenter propose?")["citation"])

    def test_ecb_effective_date_requires_policy_context(self):
        url = "https://www.ecb.europa.eu/press/pr/date/2026/html/example.html"
        page = ("Upcoming conference: 16 September 2026.\n"
                "Interest rates on the deposit facility, main refinancing operations and marginal lending facility "
                "will be increased with effect from 17 September 2026.")
        hit = select_question_evidence(snapshot(url, page), "When did the ECB interest-rate changes take effect?")["citation"]
        self.assertIn("17 September 2026", hit["quote"])
        self.assertNotIn("16 September", hit["quote"])
