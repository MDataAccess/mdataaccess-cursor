"""Test that PDF fallback triggers only where expected and fails closed."""
import unittest
from unittest.mock import Mock, patch
from snb_release_workflow import run_release
from test_snb_pdf_decision import LANDING, URL, PATH, CHANGE


def run(load):
    return run_release(LANDING, load, snapshot_at="2026-12-05T23:00:00Z")


class SNBReleaseWorkflow(unittest.TestCase):
    def test_html_decision_never_loads_advertised_pdf(self):
        data = (f'<p>{CHANGE}</p><a href="{PATH}">PDF</a>').encode()
        load = Mock(return_value=data)
        result = run(load)
        load.assert_called_once_with(LANDING)
        self.assertEqual(result["medium"], "html")
        self.assertEqual(result["fields"]["policy_rate"]["value"], "1.0")
        self.assertNotIn("value", result["fields"]["effective_date"])

    def test_forecast_script_ignored_and_only_same_release_pdf_is_loaded(self):
        data = (f'<script>{CHANGE}</script><a href="{PATH.replace("20240926", "20240925")}">Other</a>'
                f'<a href="{PATH}">PDF</a>').encode()
        load = Mock(side_effect=[data, b"bad bytes"])
        result = run(load)
        self.assertEqual(result["reads"], [LANDING, URL])
        self.assertEqual(result["status"], "pdf_unavailable_or_unreadable")
        self.assertFalse(result["evidence"])

    def test_no_fallback_to_other_path_or_official_different_release(self):
        load = Mock(return_value=(f'<a href="{PATH.replace("20240926", "20240925")}">Other</a>'
                                  f'<a href="https://other.example{PATH}">Other site</a>').encode())
        result = run(load)
        self.assertEqual(result["status"], "no_unambiguous_same_release_pdf")
        load.assert_called_once_with(LANDING)

    def test_missing_html_never_guesses_pdf_url(self):
        load = Mock(side_effect=FileNotFoundError)
        self.assertEqual(run(load)["status"], "html_unavailable")
        load.assert_called_once_with(LANDING)

    def test_legacy_advertised_english_pdf_passes_locator(self):
        load = Mock(side_effect=[f'<a href="{PATH.replace(".en.pdf", "_e.pdf")}">Legacy</a>'.encode(), b"%PDF-"])
        with patch("snb_release_workflow.extract_pdf_decision", return_value={
            "fields": {"policy_rate": {"status":"no_supported_value_in_extracted_text"}}}):
            result = run(load)
        self.assertEqual(result["reads"], [LANDING, URL.replace(".en.pdf", "_e.pdf")])
        self.assertEqual(result["status"], "no_supported_policy_rate")


if __name__ == "__main__":
    unittest.main()
