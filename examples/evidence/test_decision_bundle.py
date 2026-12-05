"""Regression tests for typed policy fields and conservative abstentions."""
from hashlib import sha256
import unittest

from decision_bundle import extract_decision
from test_central_bank_decisions import snapshot


FED = "https://www.federalreserve.gov/newsevents/pressreleases/monetary20241107a.htm"
ECB = "https://www.ecb.europa.eu/press/pr/date/2025/html/ecb.mp250605~1a.en.html"
SNB = "https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20250619_2"
BOJ = "https://www.boj.or.jp/en/mopo/mpmdeci/state_2025/k250124a.htm"
TRIPLE = (
    "The interest rates on the deposit facility, the main refinancing operations "
    "and the marginal lending facility will be increased to 1.00%, 1.25% and 1.50% respectively"
)
FOMC = "The Committee decided to lower the target range for the federal funds rate by 1/4 percentage point to 4-1/2 to 4-3/4 percent."


class DecisionBundle(unittest.TestCase):
    def assert_linked(self, page, out):
        refs = {f["evidence_id"] for f in out["fields"].values() if f["status"] == "supported"}
        self.assertEqual(refs, set(out["evidence"]))
        for e in out["evidence"].values():
            self.assertEqual(e["quote"], page[e["start"]:e["end"]])
            self.assertEqual(e["quote_sha256"], sha256(e["quote"].encode()).hexdigest())

    def test_ecb_four_fields_share_one_unicode_passage(self):
        page = "Préface 🇪🇺\n" + TRIPLE + ", with effect from 21 June 2025."
        out = extract_decision(snapshot(ECB, page))
        self.assertEqual({k: f["value"] for k, f in out["fields"].items()}, {
            "deposit_rate": "1.00", "refinancing_rate": "1.25",
            "marginal_lending_rate": "1.50", "effective_date": "2025-06-21"})
        self.assertEqual(len(out["evidence"]), 1)
        self.assert_linked(page, out)

    def test_ecb_ignores_unrelated_date_and_invalid_calendar_date(self):
        for page in (TRIPLE + ". The press conference is on 21 June 2025.",
                     TRIPLE + ", with effect from 31 June 2025."):
            out = extract_decision(snapshot(ECB, page))
            self.assertNotIn("value", out["fields"]["effective_date"])
            self.assertEqual(out["fields"]["deposit_rate"]["value"], "1.00")

    def test_ecb_competing_passages_abstain(self):
        out = extract_decision(snapshot(ECB, TRIPLE + ".\n" + TRIPLE.replace("1.00%", "0.75%") + "."))
        self.assertFalse(out["evidence"])

    def test_ecb_unrecognized_rate_order_does_not_guess(self):
        out = extract_decision(snapshot(ECB, TRIPLE.replace(
            "deposit facility, the main refinancing operations",
            "main refinancing operations, the deposit facility") + "."))
        self.assertFalse(out["evidence"])

    def test_fed_mixed_fractions_and_no_release_date_inference(self):
        out = extract_decision(snapshot(FED, "November 7, 2024. " + FOMC))
        self.assertEqual(out["fields"]["target_range"]["value"], {"lower":"4.5","upper":"4.75"})
        self.assertNotIn("value", out["fields"]["effective_date"])

    def test_fed_reversed_or_malformed_range_abstains(self):
        for page in (FOMC.replace("4-1/2 to 4-3/4","4-3/4 to 4-1/2"),
                     FOMC.replace("4-1/2","4-1/0")):
            self.assertFalse(extract_decision(snapshot(FED, page))["evidence"])

    def test_snb_levels_and_discount_are_different_units(self):
        page = ("The Swiss National Bank is raising the SNB policy rate by 0.25 percentage points to −0.25%. "
                "The new policy rate applies from tomorrow, 20 June 2025. "
                "The discount for sight deposits above this threshold remains unchanged at 0.25 percentage points.")
        out = extract_decision(snapshot(SNB, page))
        self.assertEqual(out["fields"]["policy_rate"]["value"], "-0.25")
        self.assertEqual(out["fields"]["effective_date"]["value"], "2025-06-20")
        self.assertEqual(out["fields"]["above_threshold_discount"]["unit"], "percentage_points")
        self.assertNotIn("evidence_id", out["fields"]["threshold_amount"])
        self.assert_linked(page, out)

    def test_boj_keeps_approximation_and_rejects_floating_dissent(self):
        adopted = "The Bank will encourage the uncollateralized overnight call rate to remain at around 0.5 percent."
        dissent = adopted.replace("0.5", "0.75")
        start = "The Policy Board of the Bank of Japan decided to set the guideline for money market operations:"
        page = start + "\n" + adopted + "\nVoting for the action: A.\n" + dissent
        out = extract_decision(snapshot(BOJ, page))
        self.assertTrue(out["fields"]["overnight_call_target"]["approximate"])
        self.assertEqual(out["fields"]["overnight_call_target"]["value"], "0.5")
        self.assertNotIn("value", out["fields"]["next_meeting_target"])
        self.assertFalse(extract_decision(snapshot(BOJ, "Voting for the action: A.\n" + dissent))["evidence"])

    def test_wrong_host_path_or_text_hash_refused(self):
        for url in (ECB.replace("www.ecb.europa.eu", "example.com"), ECB.replace(".en.", ".de."),
                    ECB.replace("https://", "http://"), ECB.replace("www.ecb.europa.eu", "www.ecb.europa.eu:443")):
            with self.subTest(url=url), self.assertRaises(ValueError):
                extract_decision(snapshot(url, TRIPLE))
        tampered = snapshot(ECB, TRIPLE)
        tampered["results"][0]["text"] += "."
        with self.assertRaises(ValueError):
            extract_decision(tampered)
