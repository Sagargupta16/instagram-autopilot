# Composio publishing schema evidence

Read 2026-12-29 at toolkit version `20261225_00`, the one `TOOLKIT_VERSION` in
`src/adapters/composio.py` pins: <https://docs.composio.dev/toolkits/instagram> and
`GET /api/v3.1/tools/{slug}?version=20261225_00` with the project's own key. "Draft check"
marks what real calls showed that day. They created drafts, which expire by themselves, and
never called a publish action.

## The toolkit version

- Every call sends `version`. Without one, API v3 runs the base version `00000000_00`
  (<https://docs.composio.dev/docs/tools-direct/toolkit-versioning>), which answers HTTP 404
  (code 2401) for `INSTAGRAM_POST_IG_USER_MEDIA`, `INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH` and
  `INSTAGRAM_GET_IG_MEDIA`. The switch of 2026-07-03 failed on that and was reverted (#15).
- `INSTAGRAM_CREATE_MEDIA_CONTAINER` at the base version lists no `thumb_offset`,
  `share_to_feed`, `alt_text` or `location_id`, and it ignores what it does not list: an
  invalid location passed without an error (draft check), and five Reels posted from
  2026-12-19 to 2026-12-22 have their first frame as the cover, not `cover_ms`. Those
  Reels read `is_shared_to_feed` true, so sending `share_to_feed` changes nothing. The
  base carousel action lists no `location_id` either.
- Composio marked the base version deprecated on 2026-11-26 (the `Composio-Deprecated-Toolkits`
  response header; it gives no end date). A dated version is deprecated 12 months after its
  date and retired 3 months later, when every call answers HTTP 410. This pin lasts until
  about 2028-03-25.
- The pin is a dated version, not `latest`, because the code reads fields of the answers;
  Composio gives the same advice. Repeat the checks below before moving it.

## Actions

- `INSTAGRAM_POST_IG_USER_MEDIA` creates the draft of an image, a Reel or a carousel child.
  `ig_user_id` is required. We send `image_url` or `video_url`, `caption`, `media_type`,
  `share_to_feed`, `thumb_offset` (integer milliseconds), `is_carousel_item`, `location_id`
  and `alt_text` (a single image or an image carousel child, at most 1,000 characters). It
  also takes `audio_name`, which we do not send, so the name stays Instagram's default.
- A Story is a draft of the same action with `media_type` `STORIES` (schema and Meta's media
  reference read 2027-01-02; a draft reached `FINISHED` that day, never published). We send `ig_user_id`, `video_url` and
  `media_type` only: `caption`, `share_to_feed`, `thumb_offset` and `alt_text` are not for
  stories. Meta takes an MP4 (H.264, AAC, 9:16) of at most 60 seconds and 100 MB. Link, poll
  and location stickers cannot be published through the API, and a story expires after 24
  hours. The publish action is the same as for a Reel.
- A draft does not show its cover, and Instagram accepted impossible `thumb_offset` values
  without an error (draft check). Only a published Reel shows that the offset was used.
- Its docs say to write hashtags as `%23`. **Do not.** Draft check: Instagram refused a
  caption with 31 raw `#` tags for having more than 30 hashtags, and accepted the same caption
  with `%23`, in which it saw none. A raw `#` arrives intact; `%23` would be printed.
- `INSTAGRAM_CREATE_CAROUSEL_CONTAINER` creates the carousel parent and is not deprecated. We
  send `ig_user_id`, `children`, `caption` and `location_id`.
- `INSTAGRAM_GET_IG_MEDIA` requires `ig_media_id`; we ask for `fields` `status_code`. Composio
  names it as the replacement of the deprecated `INSTAGRAM_GET_POST_STATUS`, while its own docs
  say published media only. Draft check: it returned `status_code` for Reel, image, carousel
  child and carousel parent drafts (`IN_PROGRESS`, `FINISHED`, and `ERROR` for a video that
  could not be fetched). All carousel children must be ready before the parent is created.
- `INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH` requires `ig_user_id` and `creation_id`. By default it
  waits up to 60 seconds for `FINISHED` before it publishes. Our own wait still runs first,
  before `before_publish`, because any failure after that callback is an uncertain outcome. It
  is not in our retry allowlist. No draft check covers it: only a real post can.
- A `location_id` that Instagram refuses comes back as "Param location_id is not a valid
  location page ID", from the draft and the carousel action alike (draft check), and is retried
  once without it. Meta also documents `INSTAGRAM_PLATFORM_API__INVALID_LOCATION_ID`, for a Page
  without location data.
- `INSTAGRAM_GET_USER_INFO` (the end card's handle) is not deprecated. With `ig_user_id`
  "me" and `fields` `username` it returned the live username at this version.
- The response envelope has a boolean `successful`, `data` and an optional `error`. A refusal by
  Instagram is HTTP 200 with `successful` false. IDs are required nonempty strings, in `data.id`.

The caller owns durable storage: `before_publish(parent_creation_id)` must
persist `publishing` before returning. Exceptions propagate unchanged from this
callback and no final request is made if it raises. Any error after that boundary
must leave the attempt uncertain until reconciled; do not fall back or replay.
