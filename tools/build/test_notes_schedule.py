from datetime import datetime, timezone
import unittest

from notes import visible_notes


class EditorialScheduleTest(unittest.TestCase):
    def setUp(self):
        self.old = {"content_id": "old", "status": "APPROVED", "published_on": "2026-12-01"}
        self.jan = {"content_id": "fixture", "status": "APPROVED", "published_on": "2027-01-01",
                    "publish_at": "2027-01-01T12:00:00-05:00"}
        self.draft = dict(self.jan, content_id="draft", status="DRAFT")

    def check_ids(self, instant, expected):
        self.assertEqual([item["content_id"] for item in visible_notes(
            [self.old, self.jan, self.draft], datetime.fromisoformat(instant))], expected)

    def test_before_due(self):
        self.check_ids("2027-01-01T16:59:59+00:00", ["old"])

    def test_at_due(self):
        self.check_ids("2027-01-01T17:00:00+00:00", ["old", "fixture"])

    def test_after_due_rebuild_keeps_previous(self):
        self.check_ids("2027-01-05T17:00:00+00:00", ["old", "fixture"])

    def test_draft_never_visible(self):
        self.assertEqual(visible_notes([self.draft], datetime(2027, 2, 1, tzinfo=timezone.utc)), [])

    def test_no_offset_rejected(self):
        with self.assertRaises(ValueError):
            visible_notes([dict(self.jan, publish_at="2027-01-01T12:00:00")])

    def test_date_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            visible_notes([dict(self.jan, published_on="2027-01-02")])

    def test_timezone_naive_clock_rejected(self):
        with self.assertRaises(ValueError):
            visible_notes([self.old], datetime(2027, 1, 1))


if __name__ == "__main__":
    unittest.main()
