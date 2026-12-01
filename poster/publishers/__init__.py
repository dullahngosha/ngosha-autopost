from ..config import Config
from .base import PublishResult


def make_publisher(platform: str, cfg: Config):
    if cfg.dry_run:
        from .dry_run import DryRunPublisher

        return DryRunPublisher(cfg)
    if platform == "instagram":
        from .meta import InstagramPublisher

        return InstagramPublisher(cfg)
    if platform == "facebook":
        from .meta import FacebookPublisher

        return FacebookPublisher(cfg)
    if platform == "youtube":
        from .youtube import YouTubePublisher

        return YouTubePublisher(cfg)
    if platform == "tiktok":
        from .tiktok import TikTokPublisher

        return TikTokPublisher(cfg)
    raise ValueError(f"Jukwaa lisilojulikana: {platform}")


__all__ = ["make_publisher", "PublishResult"]
