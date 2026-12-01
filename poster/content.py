import json
import re
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from .config import PLATFORMS

TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


class ContentError(Exception):
    pass


@dataclass(frozen=True)
class Post:
    post_id: str
    type: str  # "carousel" | "video"
    caption: str
    title: str | None
    files: tuple[str, ...]
    times: dict[str, str]


@dataclass(frozen=True)
class Day:
    folder: Path
    date: date
    posts: tuple[Post, ...]

    @property
    def name(self) -> str:
        return self.folder.name

    def media_path(self, relpath: str) -> Path:
        return self.folder / relpath


def _parse_day(folder: Path) -> Day:
    posts_file = folder / "posts.json"
    try:
        raw = json.loads(posts_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ContentError(f"{posts_file}: JSON si sahihi ({exc})") from exc

    try:
        day_date = datetime.strptime(raw["date"], "%Y-%m-%d").date()
    except (KeyError, ValueError) as exc:
        raise ContentError(f"{posts_file}: 'date' haipo au si YYYY-MM-DD") from exc

    posts: list[Post] = []
    seen_ids: set[str] = set()
    for item in raw.get("posts", []):
        post_id = str(item.get("id", "")).strip()
        if not post_id:
            raise ContentError(f"{posts_file}: post haina 'id'")
        if post_id in seen_ids:
            raise ContentError(f"{posts_file}: id '{post_id}' imerudiwa")
        seen_ids.add(post_id)

        post_type = item.get("type")
        if post_type not in ("carousel", "video"):
            raise ContentError(f"{posts_file}: '{post_id}' ina type '{post_type}' isiyojulikana")

        caption = str(item.get("caption", "")).strip()
        if not caption:
            raise ContentError(f"{posts_file}: '{post_id}' haina caption")

        title = item.get("title")
        if title is not None:
            title = str(title).strip() or None

        if post_type == "carousel":
            files = tuple(str(f) for f in item.get("files", []))
            if not files:
                raise ContentError(f"{posts_file}: '{post_id}' haina 'files'")
        else:
            single = item.get("file")
            if not single:
                raise ContentError(f"{posts_file}: '{post_id}' haina 'file'")
            files = (str(single),)

        times_raw = item.get("times") or {}
        times: dict[str, str] = {}
        for platform, hhmm in times_raw.items():
            if platform not in PLATFORMS:
                raise ContentError(f"{posts_file}: '{post_id}' ina jukwaa '{platform}' lisilojulikana")
            if not TIME_RE.match(str(hhmm)):
                raise ContentError(f"{posts_file}: '{post_id}' 'times.{platform}' si HH:MM")
            times[platform] = str(hhmm)
        if not times:
            raise ContentError(f"{posts_file}: '{post_id}' haina 'times'")

        posts.append(Post(post_id, post_type, caption, title, files, times))

    posts.sort(key=lambda p: min(p.times.values()))
    return Day(folder=folder, date=day_date, posts=tuple(posts))


def load_days(content_dir: Path) -> list[Day]:
    if not content_dir.is_dir():
        raise ContentError(f"Folda ya maudhui haipo: {content_dir}")
    days = []
    for folder in sorted(content_dir.iterdir()):
        if not folder.is_dir() or folder.name.startswith("."):
            continue
        if not (folder / "posts.json").is_file():
            continue
        days.append(_parse_day(folder))
    days.sort(key=lambda d: (d.date, d.name))
    return days


def check_days(days: list[Day]) -> list[str]:
    issues: list[str] = []
    for day in days:
        for post in day.posts:
            for rel in post.files:
                if not day.media_path(rel).is_file():
                    issues.append(f"{day.name}/{post.post_id}: faili haipo: {rel}")
            if post.type == "carousel":
                if not 2 <= len(post.files) <= 10:
                    issues.append(
                        f"{day.name}/{post.post_id}: carousel ina picha {len(post.files)} (inahitaji 2-10)"
                    )
                for rel in post.files:
                    if not rel.lower().endswith((".png", ".jpg", ".jpeg")):
                        issues.append(f"{day.name}/{post.post_id}: carousel ina faili si picha: {rel}")
            elif not post.files[0].lower().endswith(".mp4"):
                issues.append(f"{day.name}/{post.post_id}: video si .mp4: {post.files[0]}")
    return issues
