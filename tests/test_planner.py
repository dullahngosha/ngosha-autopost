import json
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from poster.config import EAT
from poster.content import ContentError, check_days, load_days
from poster.planner import build_entries, due_entries, is_blocked


def make_day(root: Path, name: str, payload: dict, files: list[str]) -> None:
    folder = root / name
    folder.mkdir(parents=True)
    (folder / "posts.json").write_text(json.dumps(payload), encoding="utf-8")
    for rel in files:
        path = folder / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x")


BASE_POST = {
    "id": "am-video",
    "type": "video",
    "file": "video.mp4",
    "caption": "Jaribio #AIkwaKiswahili",
    "times": {"instagram": "07:30", "facebook": "07:35"},
}

CAROUSEL_POST = {
    "id": "midday-carousel",
    "type": "carousel",
    "files": ["c/01.png", "c/02.png"],
    "caption": "Carousel",
    "times": {"instagram": "13:00"},
}


class ContentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_load_days(self) -> None:
        make_day(
            self.root,
            "siku-01",
            {"date": "2026-12-02", "posts": [BASE_POST, CAROUSEL_POST]},
            ["video.mp4", "c/01.png", "c/02.png"],
        )
        days = load_days(self.root)
        self.assertEqual(len(days), 1)
        self.assertEqual(days[0].date, date(2026, 12, 2))
        self.assertEqual(days[0].posts[0].post_id, "am-video")
        self.assertEqual(days[0].posts[0].times["instagram"], "07:30")
        self.assertEqual(check_days(days), [])

    def test_missing_media_reported(self) -> None:
        make_day(self.root, "siku-01", {"date": "2026-12-02", "posts": [BASE_POST]}, [])
        issues = check_days(load_days(self.root))
        self.assertTrue(any("video.mp4" in issue for issue in issues))

    def test_bad_time_rejected(self) -> None:
        bad = dict(BASE_POST, times={"instagram": "7:30"})
        make_day(self.root, "siku-01", {"date": "2026-12-02", "posts": [bad]}, ["video.mp4"])
        with self.assertRaises(ContentError):
            load_days(self.root)


class PlannerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        make_day(
            self.root,
            "siku-01",
            {"date": "2026-12-02", "posts": [BASE_POST, CAROUSEL_POST]},
            ["video.mp4", "c/01.png", "c/02.png"],
        )
        self.entries = build_entries(load_days(self.root))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def now(self, hhmm: str) -> datetime:
        hh, mm = (int(x) for x in hhmm.split(":"))
        return datetime(2026, 12, 2, hh, mm, tzinfo=EAT)

    def due(self, hhmm: str, state: dict | None = None, dry_run: bool = True) -> list[str]:
        state = state or {}
        found = due_entries(
            self.entries,
            self.now(hhmm),
            state.get,
            dry_run=dry_run,
            grace_minutes=120,
            max_attempts=3,
        )
        return [e.key for e in found]

    def test_scheduled_time_and_order(self) -> None:
        self.assertEqual(self.entries[0].scheduled.hour, 7)
        self.assertEqual(self.entries[0].scheduled.minute, 30)
        keys = [e.key for e in self.entries]
        self.assertEqual(
            keys,
            [
                "2026-12-02|am-video|instagram",
                "2026-12-02|am-video|facebook",
                "2026-12-02|midday-carousel|instagram",
            ],
        )

    def test_due_window(self) -> None:
        self.assertEqual(self.due("07:00"), [])
        self.assertEqual(self.due("07:30"), ["2026-12-02|am-video|instagram"])
        self.assertEqual(self.due("07:34"), ["2026-12-02|am-video|instagram"])
        self.assertEqual(self.due("07:35"), ["2026-12-02|am-video|instagram", "2026-12-02|am-video|facebook"])
        self.assertEqual(self.due("10:00"), [])

    def test_state_blocks(self) -> None:
        key = "2026-12-02|am-video|instagram"
        # posted ina-block kila wakati
        self.assertNotIn(key, self.due("07:35", {key: {"status": "posted"}}, dry_run=True))
        self.assertNotIn(key, self.due("07:35", {key: {"status": "posted"}}, dry_run=False))
        # dry_run ina-block dry-run tu
        self.assertNotIn(key, self.due("07:35", {key: {"status": "dry_run"}}, dry_run=True))
        self.assertIn(key, self.due("07:35", {key: {"status": "dry_run"}}, dry_run=False))
        # error inajaribiwa hadi max_attempts
        self.assertIn(key, self.due("07:35", {key: {"status": "error", "attempts": 2}}, dry_run=True))
        self.assertNotIn(key, self.due("07:35", {key: {"status": "error", "attempts": 3}}, dry_run=True))

    def test_is_blocked(self) -> None:
        self.assertFalse(is_blocked(None, True, 3))
        self.assertTrue(is_blocked({"status": "posted"}, True, 3))
        self.assertTrue(is_blocked({"status": "error", "attempts": 5}, True, 3))


if __name__ == "__main__":
    unittest.main()
