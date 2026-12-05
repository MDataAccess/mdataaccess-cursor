from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from snb_pdf_decision import ORIGIN
from snb_watch import INDEX, assessment_links, check_once, fetch_official, load_state

ROOT = "/en/publications/communication/press-releases-restricted/pre_"
OLDER = "20250619_2"
LATEST = "20260924"
NEWER = "20261217"
NOW = datetime(2026, 12, 20, tzinfo=timezone.utc)
HOLD = b"<p>The Swiss National Bank is leaving the SNB policy rate unchanged at 0%.</p>"


def link(slug, heading):
    return f'<a href="{ROOT + slug}"><span>Monetary policy assessment of {heading}</span></a>'


class SNBWatch(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "ledger.json"

    def test_filters_non_assessments_future_dates_and_mismatches(self):
        html = (link(LATEST, "24 September 2026") + link(NEWER, "17 December 2026")
                + link("20260923", "24 September 2026")
                + f'<a href="{ROOT}20261001">Other press release</a>')
        found = assessment_links(html, date(2026, 12, 5))
        self.assertEqual(found, [(date(2026, 9, 24), ORIGIN + ROOT + LATEST)])

    def test_fresh_then_repeat_then_new_release(self):
        old_index = (link(OLDER, "19 June 2025") + link(LATEST, "24 September 2026")).encode()
        new_index = old_index + link(NEWER, "17 December 2026").encode()
        load = Mock(side_effect=[old_index, HOLD, old_index, new_index, HOLD])
        initial = check_once(self.path, load, now=NOW)
        self.assertEqual(initial["status"], "added")
        self.assertEqual(initial["release"]["release_date"], "2026-09-24")
        self.assertIsNone(initial["release"]["effective_date"])
        self.assertEqual(initial["requests"], [INDEX, ORIGIN + ROOT + LATEST])
        before = self.path.read_bytes()
        repeat = check_once(self.path, load, now=NOW)
        self.assertEqual(repeat["status"], "unchanged")
        self.assertEqual(repeat["requests"], [INDEX])
        self.assertEqual(self.path.read_bytes(), before)
        newer = check_once(self.path, load, now=NOW)
        self.assertEqual(newer["release"]["release_date"], "2026-12-17")
        self.assertEqual(len(load_state(self.path)), 2)

    def test_source_failure_does_not_create_ledger_or_skip_newer(self):
        html = link(LATEST, "24 September 2026").encode()
        load = Mock(side_effect=[html, OSError("missing"), html, HOLD])
        self.assertEqual(check_once(self.path, load, now=NOW)["status"], "needs_review")
        self.assertFalse(self.path.exists())
        self.assertEqual(check_once(self.path, load, now=NOW)["status"], "added")

    def test_ambiguous_index_does_not_fetch_release(self):
        html = (link(LATEST, "24 September 2026") + link(LATEST + "_2", "24 September 2026")).encode()
        load = Mock(return_value=html)
        self.assertEqual(check_once(self.path, load, now=NOW)["reason"], "multiple_links_for_release_date")
        load.assert_called_once_with(INDEX)

    def test_corrupt_state_does_not_overwrite_or_touch_network(self):
        self.path.write_text("invalid JSON")
        load = Mock()
        with self.assertRaises(ValueError):
            check_once(self.path, load, now=NOW)
        load.assert_not_called()
        self.assertEqual(self.path.read_text(), "invalid JSON")

    def test_public_fetch_refuses_outside_scope_and_pdf_without_opt_in(self):
        pdf = (ORIGIN + "/public/asset/en/www-snb-ch/publications/communication/press-releases-restricted/"
               "pre_20240926/publications0_en/pre_20240926.en.pdf")
        with self.assertRaises(ValueError):
            fetch_official(pdf)
        with self.assertRaises(ValueError):
            fetch_official(INDEX + "?unrecognized=1")


if __name__ == "__main__":
    unittest.main()
