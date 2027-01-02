"""Tests for Story publishing."""

from __future__ import annotations

from unittest.mock import Mock

import pytest

from src.publishing import story


@pytest.fixture
def execute(monkeypatch) -> Mock:
    fake = Mock(
        side_effect=[
            {"data": {"id": "story_container"}, "successful": True},
            {"data": {"status_code": "FINISHED"}, "successful": True},
            {"data": {"id": "story_media"}, "successful": True},
        ]
    )
    monkeypatch.setattr(story, "execute_action", fake)
    return fake


def test_the_container_carries_only_story_fields_and_is_published_once(execute) -> None:
    assert story.publish_story("https://v.example/a.mp4") == "story_media"

    create, status, publish = execute.call_args_list
    assert create.args == ("INSTAGRAM_POST_IG_USER_MEDIA",)
    assert create.kwargs["params"] == {
        "ig_user_id": "123456",
        "video_url": "https://v.example/a.mp4",
        "media_type": "STORIES",
    }
    assert status.kwargs["params"]["ig_media_id"] == "story_container"
    assert publish.args == ("INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH",)
    assert publish.kwargs["params"] == {"ig_user_id": "123456", "creation_id": "story_container"}


def test_a_story_waits_as_long_as_a_reel(execute, monkeypatch) -> None:
    ready = Mock(side_effect=TimeoutError("not ready"))
    monkeypatch.setattr(story, "wait_until_ready", ready)

    with pytest.raises(TimeoutError):
        story.publish_story("https://v.example/a.mp4")

    assert ready.call_args.kwargs == {"max_wait_seconds": story.REEL_PUBLISH_MAX_WAIT_SECONDS}
    execute.assert_called_once()  # the container; nothing was published
