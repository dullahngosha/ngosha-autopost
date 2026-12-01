import json
import time

import requests

from ..config import Config
from ..planner import Entry
from .base import PublishError, PublishResult

IG_POLL_ATTEMPTS = 60
IG_POLL_SECONDS = 5
UPLOAD_TIMEOUT = 600


def _raise_for_graph(resp: requests.Response, action: str) -> dict:
    if resp.status_code >= 400:
        try:
            err = resp.json().get("error", {})
            detail = f"{err.get('message', '')} (code {err.get('code', '?')})"
        except ValueError:
            detail = resp.text[:300]
        raise PublishError(f"{action}: {detail}")
    return resp.json()


class _MetaBase:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.graph = f"https://graph.facebook.com/{cfg.api_version}"

    def _post(self, url: str, *, data: dict | None = None, files=None, action: str) -> dict:
        resp = requests.post(url, data=data, files=files, timeout=UPLOAD_TIMEOUT)
        return _raise_for_graph(resp, action)

    def _get(self, url: str, params: dict, action: str) -> dict:
        resp = requests.get(url, params=params, timeout=60)
        return _raise_for_graph(resp, action)

    def _permalink(self, node_id: str, fields: str, token: str, fallback: str = "") -> str:
        try:
            info = self._get(f"{self.graph}/{node_id}", {"fields": fields, "access_token": token}, "permalink")
            return info.get(fields, "") or fallback
        except PublishError:
            return fallback


class InstagramPublisher(_MetaBase):
    def publish(self, entry: Entry) -> PublishResult:
        creds = self.cfg.require("FB_PAGE_TOKEN", "IG_USER_ID")
        token, ig_id = creds["FB_PAGE_TOKEN"], creds["IG_USER_ID"]
        if entry.post.type == "carousel":
            media_id = self._publish_carousel(entry, ig_id, token)
        else:
            media_id = self._publish_reel(entry, ig_id, token)
        url = self._permalink(media_id, "permalink", token, fallback="https://www.instagram.com/")
        return PublishResult("posted", url=url, external_id=media_id)

    def _container(self, ig_id: str, token: str, **params) -> str:
        data = {**params, "access_token": token}
        result = self._post(f"{self.graph}/{ig_id}/media", data=data, action="Instagram container")
        return result["id"]

    def _publish(self, ig_id: str, token: str, container_id: str) -> str:
        result = self._post(
            f"{self.graph}/{ig_id}/media_publish",
            data={"creation_id": container_id, "access_token": token},
            action="Instagram publish",
        )
        return result["id"]

    def _wait_finished(self, container_id: str, token: str) -> None:
        for _ in range(IG_POLL_ATTEMPTS):
            info = self._get(
                f"{self.graph}/{container_id}",
                {"fields": "status_code,status", "access_token": token},
                "Instagram status",
            )
            code = info.get("status_code")
            if code == "FINISHED":
                return
            if code == "ERROR":
                raise PublishError(f"Instagram processing: {info.get('status', 'ERROR')}")
            time.sleep(IG_POLL_SECONDS)
        raise PublishError("Instagram container haikumaliza processing kwa muda uliotarajiwa")

    def _publish_carousel(self, entry: Entry, ig_id: str, token: str) -> str:
        item_ids = [
            self._container(ig_id, token, image_url=self.cfg.media_url(self.cfg.repo_path(p)), is_carousel_item="true")
            for p in entry.media_paths
        ]
        container = self._container(
            ig_id,
            token,
            media_type="CAROUSEL",
            children=",".join(item_ids),
            caption=entry.post.caption,
        )
        self._wait_finished(container, token)
        return self._publish(ig_id, token, container)

    def _publish_reel(self, entry: Entry, ig_id: str, token: str) -> str:
        container = self._container(
            ig_id,
            token,
            media_type="REELS",
            video_url=self.cfg.media_url(self.cfg.repo_path(entry.media_paths[0])),
            caption=entry.post.caption,
            share_to_feed="true",
        )
        self._wait_finished(container, token)
        return self._publish(ig_id, token, container)


class FacebookPublisher(_MetaBase):
    def publish(self, entry: Entry) -> PublishResult:
        creds = self.cfg.require("FB_PAGE_TOKEN", "FB_PAGE_ID")
        token, page_id = creds["FB_PAGE_TOKEN"], creds["FB_PAGE_ID"]
        if entry.post.type == "carousel":
            post_id = self._publish_carousel(entry, page_id, token)
        else:
            post_id = self._publish_video(entry, page_id, token)
        url = self._permalink(post_id, "permalink_url", token, fallback=f"https://www.facebook.com/{post_id}")
        return PublishResult("posted", url=url, external_id=post_id)

    def _publish_video(self, entry: Entry, page_id: str, token: str) -> str:
        path = entry.media_paths[0]
        with path.open("rb") as fh:
            result = self._post(
                f"https://graph-video.facebook.com/{self.cfg.api_version}/{page_id}/videos",
                data={"description": entry.post.caption, "access_token": token},
                files={"source": (path.name, fh, "video/mp4")},
                action="Facebook video",
            )
        return result["id"]

    def _publish_carousel(self, entry: Entry, page_id: str, token: str) -> str:
        photo_ids = []
        for path in entry.media_paths:
            with path.open("rb") as fh:
                result = self._post(
                    f"{self.graph}/{page_id}/photos",
                    data={"published": "false", "access_token": token},
                    files={"source": (path.name, fh, "image/png")},
                    action="Facebook photo",
                )
            photo_ids.append({"media_fbid": result["id"]})
        result = self._post(
            f"{self.graph}/{page_id}/feed",
            data={
                "message": entry.post.caption,
                "attached_media": json.dumps(photo_ids),
                "access_token": token,
            },
            action="Facebook feed",
        )
        return result["id"]
