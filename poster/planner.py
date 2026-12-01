import json
from dataclasses import dataclass
from datetime import date, datetime, time
from pathlib import Path

from .config import EAT
from .content import Day, Post


@dataclass(frozen=True)
class Entry:
    day: Day
    post: Post
    platform: str
    scheduled: datetime

    @property
    def key(self) -> str:
        return f"{self.day.date.isoformat()}|{self.post.post_id}|{self.platform}"

    @property
    def media_paths(self) -> tuple[Path, ...]:
        return tuple(self.day.media_path(rel) for rel in self.post.files)


def build_entries(days: list[Day]) -> list[Entry]:
    entries: list[Entry] = []
    for day in days:
        for post in day.posts:
            for platform, hhmm in post.times.items():
                hh, mm = (int(x) for x in hhmm.split(":"))
                entries.append(
                    Entry(
                        day=day,
                        post=post,
                        platform=platform,
                        scheduled=datetime.combine(day.date, time(hh, mm), tzinfo=EAT),
                    )
                )
    entries.sort(key=lambda e: e.scheduled)
    return entries


def is_blocked(record: dict | None, dry_run: bool, max_attempts: int) -> bool:
    if not record:
        return False
    status = record.get("status")
    if status == "posted":
        return True
    if status == "dry_run" and dry_run:
        return True
    attempts = int(record.get("attempts", 0))
    return status == "error" and attempts >= max_attempts


def due_entries(
    entries: list[Entry],
    now: datetime,
    state_get,
    dry_run: bool,
    grace_minutes: int,
    max_attempts: int,
) -> list[Entry]:
    due: list[Entry] = []
    for entry in entries:
        if entry.scheduled > now:
            continue
        age_minutes = (now - entry.scheduled).total_seconds() / 60
        if age_minutes > grace_minutes:
            continue
        if is_blocked(state_get(entry.key), dry_run, max_attempts):
            continue
        due.append(entry)
    return due


def entries_for_date(entries: list[Entry], day: date, now: datetime, force: bool) -> list[Entry]:
    picked = [e for e in entries if e.day.date == day]
    if force:
        return picked
    return [e for e in picked if e.scheduled <= now]
