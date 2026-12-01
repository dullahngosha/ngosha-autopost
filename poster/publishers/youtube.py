import os
import re

from ..config import Config
from ..planner import Entry
from .base import PublishError, PublishResult

TOKEN_URI = "https://oauth2.googleapis.com/token"


def _clean_title(entry: Entry) -> str:
    title = entry.post.title or entry.post.caption.splitlines()[0]
    title = re.sub(r"\s+", " ", title).strip()
    if "#shorts" not in title.lower() and len(title) + 8 <= 100:
        title += " #shorts"
    return title[:100]


def _tags(caption: str) -> list[str]:
    seen: list[str] = []
    total = 0
    for tag in re.findall(r"#([\w]+)", caption):
        if tag in seen:
            continue
        if total + len(tag) + 1 > 450 or len(seen) >= 15:
            break
        seen.append(tag)
        total += len(tag) + 1
    return seen


class YouTubePublisher:
    def __init__(self, cfg: Config):
        self.cfg = cfg

    def publish(self, entry: Entry) -> PublishResult:
        try:
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build
            from googleapiclient.errors import HttpError
            from googleapiclient.http import MediaFileUpload
        except ImportError as exc:
            raise PublishError(f"Pakiti za Google hazipo: {exc}") from exc

        creds_env = self.cfg.require(
            "YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN"
        )
        creds = Credentials(
            token=None,
            refresh_token=creds_env["YOUTUBE_REFRESH_TOKEN"],
            token_uri=TOKEN_URI,
            client_id=creds_env["YOUTUBE_CLIENT_ID"],
            client_secret=creds_env["YOUTUBE_CLIENT_SECRET"],
        )
        youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)

        body = {
            "snippet": {
                "title": _clean_title(entry),
                "description": entry.post.caption[:4900],
                "tags": _tags(entry.post.caption),
                "categoryId": os.environ.get("YT_CATEGORY_ID", "28"),
            },
            "status": {
                "privacyStatus": os.environ.get("YT_PRIVACY", "public"),
                "selfDeclaredMadeForKids": False,
            },
        }
        media = MediaFileUpload(str(entry.media_paths[0]), chunksize=-1, resumable=True, mimetype="video/mp4")
        request = youtube.videos().insert(part="snippet,status", body=body, media_body=media, notifySubscribers=True)

        response = None
        while response is None:
            try:
                _, response = request.next_chunk()
            except HttpError as exc:
                raise PublishError(f"YouTube upload: {exc}") from exc

        video_id = response["id"]
        return PublishResult("posted", url=f"https://youtu.be/{video_id}", external_id=video_id)
