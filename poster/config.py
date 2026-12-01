import os
from dataclasses import dataclass
from datetime import timedelta, timezone
from pathlib import Path

EAT = timezone(timedelta(hours=3), "EAT")
PLATFORMS = ("instagram", "facebook", "tiktok", "youtube")
GRAPH_VERSION = os.environ.get("GRAPH_VERSION", "v23.0")


class ConfigError(RuntimeError):
    pass


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in ("1", "true", "yes", "ndio")


@dataclass
class Config:
    root: Path
    content_dir: Path
    state_file: Path
    logs_dir: Path
    dry_run: bool
    grace_minutes: int
    max_attempts: int
    media_base_url: str

    def repo_path(self, path: Path) -> str:
        try:
            return path.resolve().relative_to(self.root).as_posix()
        except ValueError:
            return path.name

    def media_url(self, relpath: str) -> str:
        if not self.media_base_url:
            raise ConfigError(
                "MEDIA_BASE_URL haijawekwa. Instagram inahitaji link ya umma ya faili "
                "(mfano raw.githubusercontent.com ya repo ya umma)."
            )
        base = self.media_base_url.rstrip("/")
        return f"{base}/{relpath.lstrip('/')}"

    def require(self, *names: str) -> dict[str, str]:
        missing = [n for n in names if not os.environ.get(n, "").strip()]
        if missing:
            raise ConfigError("Secret/variable hazipo: " + ", ".join(missing))
        return {n: os.environ[n].strip() for n in names}

    @property
    def api_version(self) -> str:
        return GRAPH_VERSION


def _default_media_base() -> str:
    explicit = os.environ.get("MEDIA_BASE_URL", "").strip()
    if explicit:
        return explicit
    repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
    sha = os.environ.get("GITHUB_SHA", "").strip()
    if repo and sha:
        return f"https://raw.githubusercontent.com/{repo}/{sha}"
    return ""


def load_config(dry_run: bool | None = None, root: Path | None = None) -> Config:
    root = (root or Path(__file__).resolve().parent.parent).resolve()
    if dry_run is None:
        dry_run = _env_bool("POSTER_DRY_RUN", True)
    return Config(
        root=root,
        content_dir=Path(os.environ.get("POSTER_CONTENT_DIR", root / "content")).resolve(),
        state_file=Path(os.environ.get("POSTER_STATE_FILE", root / "state" / "posted.json")).resolve(),
        logs_dir=Path(os.environ.get("POSTER_LOGS_DIR", root / "logs")).resolve(),
        dry_run=dry_run,
        grace_minutes=int(os.environ.get("POSTER_GRACE_MINUTES", "120")),
        max_attempts=int(os.environ.get("POSTER_MAX_ATTEMPTS", "3")),
        media_base_url=_default_media_base(),
    )
