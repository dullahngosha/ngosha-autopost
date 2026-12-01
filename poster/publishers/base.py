from dataclasses import dataclass


@dataclass
class PublishResult:
    status: str  # "posted" | "dry_run" | "error"
    url: str = ""
    external_id: str = ""
    note: str = ""


class PublishError(RuntimeError):
    pass
