"""One queued pair posted into a claimed slot instead of generated content: the same claim,
checkpoint and receipt rules as a generated post, and never a fallback to generated content.
Every pair a run tries goes through `attempt` on its own (`queue_attempts` moves on past a
pair that is bad in its own files)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime
from typing import Any

from src.adapters import cloudinary_host, composio
from src.adapters.reel_queue import QueuedReel, ReelQueue
from src.content.dedup import record_post
from src.flows.queued_reel_flow import post_queued_reel
from src.publishing.story import MAX_S, publish_story
from src.slots import checkpoint
from src.state.ledger import Ledger

log = logging.getLogger(__name__)


def published_titles(slots: dict[str, Any]) -> set[str]:
    """Topics with a published receipt: a queued title among them never posts again."""
    return {
        entry["topic"]
        for entry in slots.values()
        if entry.get("status") == "published" and entry.get("topic")
    }


def attempt(
    item: QueuedReel,
    queue: ReelQueue,
    key: str,
    config: dict[str, Any],
    ledger: Ledger | None,
    *,
    clock: Callable[[], datetime],
    dry_run: bool,
) -> dict[str, str | None]:
    """Post `item` into the claimed `key`, rename it `posted-` and share it as a Story; returns
    the media IDs for the run summary (`media_id` is None for a preview) and raises whatever
    failed before the receipt was final, leaving the receipt to the caller."""
    entry = item.entry
    if not dry_run:
        cloudinary_host.configure()
        composio.verify_auth()
        cloudinary_host.verify_auth()
    if ledger:
        content = {
            "caption": entry.caption,
            "hashtags": entry.hashtags,
            "sources": entry.sources,
            "alt_texts": [entry.alt_text],
        }
        ledger.remember(key, entry.title, content, clock())
        record_post(entry.title)
    guard = None if dry_run else checkpoint.guard(config, ledger, key, clock)
    posted = post_queued_reel(item, queue, dry_run=dry_run, before_publish=guard)
    if posted is None:
        return {"media_id": None}
    media_id, video_url = posted
    if ledger:
        ledger.complete(key, media_id, clock())
    try:
        queue.mark_posted(item)
    except Exception as error:
        # The published receipt already keeps this title from posting again.
        log.warning(
            "Reel %s published, but queue entry %s was not renamed (%s)",
            media_id,
            item.slug,
            type(error).__name__,
        )
    story_id = _share_story(item, video_url) if config["share_to_story"] else None
    return {"media_id": media_id} | ({"story_media_id": story_id} if story_id else {})


def _share_story(item: QueuedReel, video_url: str) -> str | None:
    """The published Reel's video as a Story, best effort: the Reel's receipt is final, so a
    failure here is only logged (contract 33)."""
    if item.entry.duration_s > MAX_S:
        log.info("Reel %s is over %d s, so it is not shared as a Story", item.slug, MAX_S)
        return None
    try:
        return publish_story(video_url)
    except Exception as error:
        log.warning(
            "Reel %s published, but sharing it as a Story failed (%s)",
            item.slug,
            type(error).__name__,
        )
        return None
