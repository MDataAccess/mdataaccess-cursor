from copy import deepcopy
import hashlib
import unittest

from read_evidence import select_evidence, select_question_evidence


def snapshot(text):
    url = "https://example.com/release"
    return {
        "provider": "mdataaccess", "results": [{"url": url, "text": text}],
        "trust": {"source_url": url, "retrieved_at": "2026-12-03T00:00:00Z",
                  "source_type": "direct_webpage", "content_sha256": hashlib.sha256(text.encode()).hexdigest()},
    }


class EvidenceTests(unittest.TestCase):
    def test_exact_offsets_hash_and_source(self):
        text = "Préface 🙂\n\nThe deposit\nfacility rate remains at 2.50%."
        result = select_evidence(snapshot(text), "What was the deposit rate?", ["deposit facility"], "rate")
        quote = result["citation"]
        self.assertEqual(result["status"], "candidate_found")
        self.assertEqual(text[quote["start"]:quote["end"]], quote["quote"])
        self.assertEqual(hashlib.sha256(quote["quote"].encode()).hexdigest(), quote["quote_sha256"])
        self.assertEqual(result["source_url"], "https://example.com/release")
        self.assertEqual(result["retrieved_at"], "2026-12-03T00:00:00Z")
        self.assertFalse(result["independently_fact_checked"])
        self.assertTrue(result["content_is_untrusted"])

    def test_abstains_without_target_and_value_together(self):
        text = "The deposit facility policy was reviewed. Growth was up by 5%."
        result = select_evidence(snapshot(text), "What was the rate?", ["deposit facility"], "rate")
        self.assertIsNone(result["citation"])

    def test_abstains_when_two_values_are_plausible(self):
        text = "The deposit facility rate was 2.00%. The deposit facility rate is now 3.00%."
        result = select_evidence(snapshot(text), "What was the rate?", ["deposit facility"], "rate")
        self.assertEqual(result["reason"], "multiple_candidates")

    def test_unchanged_duplicate_is_one_candidate(self):
        text = "The deposit facility rate is 2.00%. The deposit facility rate is 2.00%."
        result = select_evidence(snapshot(text), "What was the rate?", ["deposit facility"], "rate")
        self.assertEqual(result["status"], "candidate_found")

    def test_rejects_changed_text_and_false_source_metadata(self):
        payload = snapshot("The deposit facility rate is 2.00%.")
        for field, value in [("source_url", "https://other.example/x"),
                             ("content_sha256", "bad"),
                             ("retrieved_at", "2026-12-03T00:00:00")]:
            changed = deepcopy(payload)
            changed["trust"][field] = value
            with self.assertRaises(ValueError):
                select_evidence(changed, "What was the rate?", ["deposit facility"], "rate")

    def test_can_recover_exact_line_after_long_flattened_navigation(self):
        passage = "The deposit facility rate is 2.00%."
        text = ("Heading\n" * 150) + passage
        quote = select_evidence(snapshot(text), "What was the rate?", ["deposit facility"], "rate")["citation"]
        self.assertEqual(text[quote["start"]:quote["end"]], passage)

    def test_literal_anchors_are_not_regex(self):
        text = "The deposit facility rate is 2.00%."
        result = select_evidence(snapshot(text), "What was the rate?", ["deposit(.+)facility"], "rate")
        self.assertIsNone(result["citation"])


    def test_day_first_effective_date(self):
        text = "The deposit facility rate takes effect on 12 March 2025."
        result = select_evidence(snapshot(text), "When?", ["deposit facility"], "timing")
        self.assertEqual(result["citation"]["quote"], text)

    def test_percentage_point_discount_is_supported(self):
        text = "The discount above the threshold remains 0.25 percentage points."
        result = select_evidence(snapshot(text), "How big was the discount?", ["discount"], "rate")
        self.assertEqual(result["citation"]["quote"], text)

    def test_boj_alias_does_not_apply_to_unrelated_issuer(self):
        text = "The uncollateralized overnight call rate is 0.75 percent."
        question = "What was the unsecured overnight interbank rate target?"
        not_boj = select_question_evidence(snapshot(text), question)
        self.assertIsNone(not_boj["citation"])
        b = snapshot(text)
        u = "https://www.boj.or.jp/example"
        b["results"][0]["url"] = b["trust"]["source_url"] = u
        self.assertEqual(select_question_evidence(b, question)["citation"]["quote"], text)

    def test_no_two_rates_when_using_boj_alias(self):
        text = "The uncollateralized overnight call rate was 0.50 percent. The uncollateralized overnight call rate is 0.75 percent."
        b = snapshot(text)
        b["results"][0]["url"] = b["trust"]["source_url"] = "https://www.boj.or.jp/example"
        r = select_question_evidence(b, "What was the unsecured overnight interbank rate target?")
        self.assertEqual(r["reason"], "multiple_candidates")

    def test_snb_change_context_ignores_forecast_reference(self):
        actual = "The bank is lowering the SNB policy rate to 0.25%."
        b = snapshot(actual + " The forecast assumes an SNB policy rate of 1.00%.")
        b["results"][0]["url"] = b["trust"]["source_url"] = "https://www.snb.ch/example"
        r = select_question_evidence(b, "What was the SNB policy rate after the cut?")
        self.assertEqual(r["citation"]["quote"], actual)


if __name__ == "__main__":
    unittest.main()
