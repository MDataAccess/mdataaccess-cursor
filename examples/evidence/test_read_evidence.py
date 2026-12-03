from copy import deepcopy
import hashlib
import unittest

from read_evidence import select_evidence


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


if __name__ == "__main__":
    unittest.main()
