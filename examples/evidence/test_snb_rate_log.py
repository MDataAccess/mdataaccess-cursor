import unittest
from unittest.mock import Mock

from snb_rate_log import update_log
from snb_release_workflow import run_release
from test_snb_pdf_decision import CHANGE, LANDING, DATE


def decision(url=LANDING):
    return run_release(url, lambda _: (CHANGE + " " + DATE).encode(),
                       snapshot_at="2026-12-05T23:00:00+00:00")


class RateLog(unittest.TestCase):
    def test_duplicate_does_not_resolve_again(self):
        resolve = Mock(side_effect=decision)
        rows, outcomes = update_log([], [LANDING, LANDING], resolve)
        rerun, receipt = update_log(rows, [LANDING], resolve)
        self.assertEqual(rerun, rows)
        self.assertEqual(len(rows), 1)
        self.assertEqual([o[1] for o in outcomes], ["added", "already_logged"])
        self.assertEqual(receipt[0][1], "already_logged")
        resolve.assert_called_once_with(LANDING)

    def test_out_of_order_and_equal_rates_preserve_distinct_releases(self):
        newer = LANDING.replace("20240926", "20240927")
        rows, _ = update_log([], [newer, LANDING], decision)
        self.assertEqual([r["release_url"] for r in rows], [LANDING, newer])
        self.assertEqual([r["policy_rate_percent"] for r in rows], ["1.0", "1.0"])

    def test_failed_release_can_be_retried(self):
        resolve = Mock(side_effect=[ValueError("source missing"), decision()])
        rows, outcomes = update_log([], [LANDING, LANDING], resolve)
        self.assertEqual([o[1] for o in outcomes], ["needs_review", "added"])
        self.assertEqual(len(rows), 1)

    def test_wrong_release_evidence_refused(self):
        bad = decision()
        hit = bad["fields"]["policy_rate"]["evidence_id"]
        bad["evidence"][hit]["url"] = LANDING.replace("20240926", "20240924")
        rows, outcomes = update_log([], [LANDING], lambda _: bad)
        self.assertEqual(rows, [])
        self.assertEqual(outcomes[0][1], "needs_review")


if __name__ == "__main__":
    unittest.main()
