from ..config import Config, ConfigError
from ..planner import Entry
from .base import PublishResult


class DryRunPublisher:
    def __init__(self, cfg: Config):
        self.cfg = cfg

    def publish(self, entry: Entry) -> PublishResult:
        notes: list[str] = []
        missing = [str(p) for p in entry.media_paths if not p.is_file()]
        if missing:
            notes.append("faili haipo: " + ", ".join(missing))
        if entry.platform == "instagram":
            try:
                urls = [self.cfg.media_url(self.cfg.repo_path(p)) for p in entry.media_paths]
                notes.append(f"media: {urls[0]}{' (+%d)' % (len(urls) - 1) if len(urls) > 1 else ''}")
            except ConfigError as exc:
                notes.append(str(exc))
        kind = "carousel" if entry.post.type == "carousel" else "video"
        notes.insert(0, f"DRY-RUN: {kind} -> {entry.platform} saa {entry.scheduled.strftime('%H:%M')}")
        status = "error" if missing else "dry_run"
        return PublishResult(status=status, note="; ".join(notes))
