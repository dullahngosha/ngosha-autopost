import json
import re
from datetime import datetime
from pathlib import Path

from .config import EAT


class State:
    def __init__(self, path: Path):
        self.path = path
        self.entries: dict[str, dict] = {}
        if path.is_file():
            raw = json.loads(path.read_text(encoding="utf-8"))
            self.entries = raw.get("entries", {})

    def get(self, key: str) -> dict | None:
        return self.entries.get(key)

    def record(self, key: str, status: str, *, url: str = "", external_id: str = "", note: str = "") -> dict:
        prev = self.entries.get(key, {})
        attempts = int(prev.get("attempts", 0)) + (1 if status == "error" else 0)
        entry = {
            "status": status,
            "attempts": attempts,
            "updated_at": datetime.now(EAT).isoformat(timespec="seconds"),
            "url": url,
            "external_id": external_id,
            "note": note,
        }
        self.entries[key] = entry
        return entry

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"entries": dict(sorted(self.entries.items()))}
        self.path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


class LogBook:
    def __init__(self, logs_dir: Path):
        self.logs_dir = logs_dir

    def append(self, when: datetime, entry_key: str, platform: str, status: str, url: str, note: str) -> None:
        day = when.strftime("%Y-%m-%d")
        path = self.logs_dir / f"{day}.md"
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        if not path.is_file():
            path.write_text(
                f"# Kumbukumbu ya kuchapisha - {day} (EAT)\n\n"
                "| Muda | Post | Jukwaa | Hali | Kiungo | Maelezo |\n"
                "|---|---|---|---|---|---|\n",
                encoding="utf-8",
            )
        cells = [when.strftime("%H:%M"), entry_key, platform, status, url or "-", note or "-"]
        row = "| " + " | ".join(_cell(c) for c in cells) + " |\n"
        with path.open("a", encoding="utf-8") as fh:
            fh.write(row)


def _cell(value: str) -> str:
    return re.sub(r"\s+", " ", str(value)).replace("|", "\\|").strip()
