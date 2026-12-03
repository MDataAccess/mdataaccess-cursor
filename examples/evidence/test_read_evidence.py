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


    def _boj_statement(self, body, path="state_2026/k260319a.htm"):
        result = snapshot(body)
        u = "https://www.boj.or.jp/en/mopo/mpmdeci/" + path
        result["trust"]["source_url"] = result["results"][0]["url"] = u
        return result

    def test_separates_adopted_rate_from_dissent_even_when_both_say_will(self):
        official = "The Bank will encourage the uncollateralized overnight call rate to remain at around 0.75 percent."
        intro = "The Policy Board of the Bank of Japan decided to set the following guideline for money market operations:\n"
        page = intro + official + "\n[Note 1]\nVoting for the action: majority.\n" + official.replace("0.75", "1.0")
        response = self._boj_statement(page)
        candidate = select_question_evidence(response, "What was the unsecured overnight interbank rate target?")
        q = candidate["citation"]
        self.assertEqual(q["role"], "adopted_guidance")
        self.assertEqual(page[q["start"]:q["end"]], official)
        self.assertEqual(q["quote_sha256"], hashlib.sha256(official.encode()).hexdigest())
        dissent = select_question_evidence(response, "What uncollateralized overnight call rate did the dissent propose?")
        self.assertIsNone(dissent["citation"])

    def test_no_fallthrough_to_proposal_without_adopted_sentence(self):
        page = ("The Policy Board of the Bank of Japan decided to set the following guideline for money market operations:\n"
                "[Note]\nVoting for the action: majority.\n"
                "The Bank will encourage the uncollateralized overnight call rate to remain at around 1.0 percent.")
        q = select_question_evidence(self._boj_statement(page), "What was the uncollateralized overnight call rate?")
        self.assertIsNone(q["citation"])
        self.assertEqual(q["reason"], "adopted_guidance_not_unique")

    def test_missing_vote_boundary_abstains(self):
        page = ("The Policy Board of the Bank of Japan decided to set the following guideline for money market operations:\n"
                "The Bank will encourage the uncollateralized overnight call rate to remain at around 0.75 percent.")
        q = select_question_evidence(self._boj_statement(page), "What was the uncollateralized overnight call rate?")
        self.assertEqual(q["reason"], "vote_note_boundary_missing")

    def test_two_unqualified_directives_in_adopted_section_abstain(self):
        page = ("The Policy Board of the Bank of Japan decided to set the following guideline for money market operations:\n"
                "The Bank will encourage the uncollateralized overnight call rate to remain at around 0.75 percent.\n"
                "The Bank will encourage the uncollateralized overnight call rate to remain at around 1.0 percent.\n"
                "Voting for the action: majority.")
        q = select_question_evidence(self._boj_statement(page), "What was the uncollateralized overnight call rate?")
        self.assertIsNone(q["citation"])

    def test_boj_rule_does_not_claim_other_url_types_are_adopted(self):
        page = ("The Policy Board of the Bank of Japan decided to set the following guideline for money market operations:\n"
                "The Bank will encourage the uncollateralized overnight call rate to remain at around 0.75 percent.\n"
                "Voting for the action: majority.")
        q = select_question_evidence(self._boj_statement(page, "minutes.htm"),
                                     "What was the uncollateralized overnight call rate?")
        self.assertNotEqual((q["citation"] or {}).get("role"), "adopted_guidance")


class FomcEvidenceTests(unittest.TestCase):
    QUESTION = "What federal funds rate target range did the FOMC announce?"
    DECISION = "The Committee decided to lower the target range for the federal funds rate by 1/4 percentage point to 4‑1/4 to 4‑1/2 percent"

    def payload(self, text, path="monetary20241218a.htm"):
        s = snapshot(text)
        s["results"][0]["url"] = s["trust"]["source_url"] = (
            "https://www.federalreserve.gov/newsevents/pressreleases/" + path
        )
        return s

    def test_returns_decision_not_dissenter_or_inflation_goal(self):
        text = "Inflation goal is 2 percent.\n" + self.DECISION + (
            ".\nA dissenter preferred to leave the range at 4‑1/2 to 4‑3/4 percent."
        )
        r = select_question_evidence(self.payload(text), self.QUESTION)
        c = r["citation"]
        self.assertEqual(c["quote"], self.DECISION)
        self.assertEqual(c["role"], "adopted_target_range")
        self.assertEqual(text[c["start"]:c["end"]], self.DECISION)
        self.assertEqual(c["quote_sha256"], hashlib.sha256(self.DECISION.encode()).hexdigest())

    def test_wont_answer_about_previous_range(self):
        r = select_question_evidence(self.payload(self.DECISION),
            "What was the target range for the federal funds rate before the decision?")
        self.assertIsNone(r["citation"])

    def test_conflicting_decisions_abstain(self):
        r = select_question_evidence(self.payload(
            self.DECISION + ".\n" + self.DECISION.replace("4‑1/2 percent", "5 percent")
        ), self.QUESTION)
        self.assertEqual(r["reason"], "fomc_decision_not_unique")

    def test_report_of_past_decision_abstains(self):
        past = "Last month, " + self.DECISION[0].lower() + self.DECISION[1:]
        r = select_question_evidence(self.payload(past), self.QUESTION)
        self.assertEqual(r["reason"], "fomc_decision_boundary_not_identified")

    def test_wrong_document_does_not_get_fomc_role(self):
        r = select_question_evidence(self.payload(self.DECISION, "other.htm"), self.QUESTION)
        self.assertNotEqual((r["citation"] or {}).get("role"), "adopted_target_range")


if __name__ == "__main__":
    unittest.main()
