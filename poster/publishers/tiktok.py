import os
import time

import requests

from ..config import Config
from ..planner import Entry
from .base import PublishError, PublishResult

OAUTH_URL = "https://open.tiktokapis.com/v2/oauth/token/"
INBOX_INIT_URL = "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/"
DIRECT_INIT_URL = "https://open.tiktokapis.com/v2/post/publish/video/init/"
STATUS_URL = "https://open.tiktokapis.com/v2/post/publish/status/fetch/"
POLL_ATTEMPTS = 40
POLL_SECONDS = 5


class TikTokPublisher:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.mode = os.environ.get("TIKTOK_MODE", "inbox").strip().lower()
        self.privacy = os.environ.get("TIKTOK_PRIVACY", "SELF_ONLY").strip()

    def _access_token(self) -> tuple[str, str]:
        creds = self.cfg.require("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REFRESH_TOKEN")
        resp = requests.post(
            OAUTH_URL,
            data={
                "client_key": creds["TIKTOK_CLIENT_KEY"],
                "client_secret": creds["TIKTOK_CLIENT_SECRET"],
                "grant_type": "refresh_token",
                "refresh_token": creds["TIKTOK_REFRESH_TOKEN"],
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=60,
        )
        payload = resp.json() if resp.content else {}
        if resp.status_code >= 400 or "access_token" not in payload:
            raise PublishError(f"TikTok token: {payload.get('error_description') or resp.text[:300]}")
        new_refresh = payload.get("refresh_token", "")
        note = ""
        if new_refresh and new_refresh != creds["TIKTOK_REFRESH_TOKEN"]:
            note = "TikTok refresh token imebadilika: sasisha secret TIKTOK_REFRESH_TOKEN"
        return payload["access_token"], note

    def publish(self, entry: Entry) -> PublishResult:
        access_token, token_note = self._access_token()
        path = entry.media_paths[0]
        size = path.stat().st_size
        source_info = {
            "source": "FILE_UPLOAD",
            "video_size": size,
            "chunk_size": size,
            "total_chunk_count": 1,
        }
        headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}

        if self.mode == "direct":
            body = {
                "post_info": {
                    "title": entry.post.caption[:2200],
                    "privacy_level": self.privacy,
                    "disable_comment": False,
                    "disable_duet": False,
                    "disable_stitch": False,
                },
                "source_info": source_info,
            }
            init_url = DIRECT_INIT_URL
        else:
            body = {"source_info": source_info}
            init_url = INBOX_INIT_URL

        resp = requests.post(init_url, json=body, headers=headers, timeout=60)
        payload = resp.json()
        if resp.status_code >= 400 or payload.get("error", {}).get("code") not in (None, "ok"):
            raise PublishError(f"TikTok init: {payload.get('error', payload)}")

        data = payload["data"]
        publish_id = data["publish_id"]
        upload_url = data["upload_url"]

        with path.open("rb") as fh:
            upload = requests.put(
                upload_url,
                data=fh,
                headers={
                    "Content-Type": "video/mp4",
                    "Content-Length": str(size),
                    "Content-Range": f"bytes 0-{size - 1}/{size}",
                },
                timeout=600,
            )
        if upload.status_code >= 400:
            raise PublishError(f"TikTok upload: {upload.status_code} {upload.text[:300]}")

        status = self._wait_status(publish_id, access_token)
        notes = [f"tiktok={self.mode} state={status}"]
        if token_note:
            notes.append(token_note)
        if status == "SEND_TO_USER_INBOX":
            notes.append("video imetumwa kwenye inbox ya app; mwenye akaunti akamilishe kuchapisha")
        return PublishResult("posted", external_id=publish_id, note="; ".join(notes))

    def _wait_status(self, publish_id: str, access_token: str) -> str:
        headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}
        last = "PROCESSING"
        for _ in range(POLL_ATTEMPTS):
            resp = requests.post(STATUS_URL, json={"publish_id": publish_id}, headers=headers, timeout=60)
            payload = resp.json()
            if resp.status_code >= 400:
                raise PublishError(f"TikTok status: {payload}")
            last = payload.get("data", {}).get("status", "PROCESSING")
            if last in ("PUBLISH_COMPLETE", "SEND_TO_USER_INBOX"):
                return last
            if last == "FAILED":
                reason = payload.get("data", {}).get("fail_reason", "")
                raise PublishError(f"TikTok imeshindikana: {reason or 'FAILED'}")
            time.sleep(POLL_SECONDS)
        raise PublishError(f"TikTok haikukamilika kwa muda uliotarajiwa (hali ya mwisho: {last})")
