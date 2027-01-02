"""Publish an already hosted video as an Instagram Story (contract 33)."""

from __future__ import annotations

import logging

from src.adapters.composio import execute_action
from src.config.settings import settings
from src.publishing.boundaries import media_id
from src.publishing.readiness import wait_until_ready
from src.publishing.reel import REEL_PUBLISH_MAX_WAIT_SECONDS

log = logging.getLogger(__name__)

MAX_S = 60  # Meta's limit for a Story video


def publish_story(video_url: str) -> str:
    """Return the Story's media ID; the publish call is made once and never retried.

    There is no checkpoint and no receipt: the caller's Reel is already recorded as published,
    so no later run comes back to this video.
    """
    container = execute_action(
        "INSTAGRAM_POST_IG_USER_MEDIA",
        params={
            "ig_user_id": settings.instagram_user_id,
            "video_url": video_url,
            "media_type": "STORIES",
        },
    )
    creation_id = media_id(container, "INSTAGRAM_POST_IG_USER_MEDIA")
    wait_until_ready(creation_id, execute_action, max_wait_seconds=REEL_PUBLISH_MAX_WAIT_SECONDS)
    published = execute_action(
        "INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH",
        params={"ig_user_id": settings.instagram_user_id, "creation_id": creation_id},
    )
    identifier = media_id(published, "INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH")
    log.info("Published Story! Media ID: %s", identifier)
    return identifier
