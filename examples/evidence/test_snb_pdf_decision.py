"""Source selection, unit boundaries and citation regressions."""
from hashlib import sha256
import unittest

from snb_pdf_decision import ORIGIN, decision_from_page, extract_pdf_decision, find_assessment_pdf

RELEASE = "pre_20240926"
LANDING = ORIGIN + "/en/publications/communication/press-releases-restricted/" + RELEASE
PATH = ("/public/asset/en/www-snb-ch/publications/communication/press-releases-restricted/"
        f"{RELEASE}/publications0_en/{RELEASE}.en.pdf")
URL = ORIGIN + PATH
HEADING = "Monetary policy assessment of 26 September 2024\n"
CHANGE = "The Swiss National Bank is lowering the SNB policy rate by 0.25 percentage points to 1.0%."
HOLD = "The Swiss National Bank is leaving the SNB policy rate unchanged at −0.25%."
DATE = "The change applies from tomorrow, 27 September 2024."


def result(page):
    return decision_from_page(URL, page, "0" * 64)


class SNBPDFDecision(unittest.TestCase):
    def test_locator_same_release_same_origin_only(self):
        ignored = (f'<a href="https://other.example{PATH}">other host</a>'
                   f'<a href="{PATH.replace("20240926", "20240927")}">other release</a>'
                   f'<a href="{PATH}?x=1">query</a>'
                   f'<script>const fake = \'<a href="{PATH}">fake</a>\';</script>')
        self.assertIsNone(find_assessment_pdf(LANDING, ignored))
        self.assertEqual(find_assessment_pdf(LANDING, ignored + f'<a href="{PATH}">English PDF</a>'), URL)

    def test_two_distinct_same_release_links_are_ambiguous(self):
        other = PATH.replace("publications0_en", "publications1_en")
        self.assertEqual(find_assessment_pdf(LANDING, f'<a href="{other}">PDF</a>'), ORIGIN + other)
        self.assertIsNone(find_assessment_pdf(LANDING, f'<a href="{PATH}">PDF 1</a><a href="{other}">PDF 2</a>'))

    def test_preserves_wrap_and_not_inferred_discount(self):
        tier = ("Banks’ sight deposits held at the SNB will be remunerated at the SNB policy rate\n"
                "up to a certain threshold, and at 0.5% above this threshold.")
        page = HEADING + CHANGE + "\n" + DATE + " " + tier
        out = result(page)
        fields = out["fields"]
        self.assertEqual(fields["above_threshold_rate"]["value"], "0.5")
        self.assertEqual(fields["above_threshold_rate"]["unit"], "percent")
        self.assertNotIn("value", fields["above_threshold_discount"])
        self.assertEqual(fields["effective_date"]["value"], "2024-09-27")
        cite = out["evidence"][fields["above_threshold_rate"]["evidence_id"]]
        self.assertEqual(cite["quote"], tier)
        self.assertEqual(cite["quote"], page[cite["start"]:cite["end"]])
        self.assertEqual(cite["quote_sha256"], sha256(tier.encode()).hexdigest())
        self.assertEqual(cite["url"], URL + "#page=1")

    def test_hold_date_not_inferred(self):
        fields = result(HEADING + HOLD + "\n" + DATE)["fields"]
        self.assertEqual(fields["policy_rate"]["value"], "-0.25")
        self.assertNotIn("value", fields["effective_date"])

    def test_duplicate_and_wrong_heading_abstain(self):
        self.assertFalse(result(HEADING + CHANGE + "\n" + CHANGE)["evidence"])
        self.assertFalse(result(HEADING.replace("26", "27") + CHANGE)["evidence"])
        self.assertFalse(result(CHANGE)["evidence"])

    def test_footer_or_invalid_date_not_selected(self):
        for text in ("\n" + "x" * 80 + " " + DATE,
                     "\n" + DATE.replace("27 September", "31 September"),
                     "\n" + DATE.replace("27 September", "25 September")):
            self.assertNotIn("value", result(HEADING + CHANGE + text)["fields"]["effective_date"])

    def test_cross_page_and_non_pdf_input_refused(self):
        with self.assertRaises(ValueError):
            result(HEADING + CHANGE + "\f" + DATE)
        with self.assertRaises(ValueError):
            extract_pdf_decision(URL, b"not pdf")
        with self.assertRaises(ValueError):
            extract_pdf_decision(URL + "?unexpected=true", b"%PDF-")


if __name__ == "__main__":
    unittest.main()
