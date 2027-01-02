# Instagram Autopilot

An Instagram publisher for a creative data and tech account, powered by AWS Bedrock, headless Chrome, ffmpeg, Cloudinary, and Composio. It posts animated SVG Reels: how-it-works explainers, one-number stat stories, and short timelines, with every number on screen traced to fetched source text.

## Current behavior

- Five weighted pillars, all animated SVG Reels:

  | Pillar | Format | Weight | Audio theme | Evidence |
  | --- | --- | --- | --- | --- |
  | `tech-explainer` | Steps: 3 to 6 icon rows joined by connectors; a packet travels to each new step, whose short detail shows only while it is active | 1.0 | chill | Tech feeds (Hugging Face, Product Hunt, GitHub, Hacker News, Google News, Guardian, Lemmy) or an evergreen mechanism |
  | `cool-stats` | One stat story with an optional icon: big-number count-up, up to 6 ranked bars, a percent ring, or a line that draws in | 1.5 | upbeat | Google News, Guardian and Lemmy records that state the number |
  | `history-timeline` | "The story of X": 4 to 6 dated milestones down a rail of icon nodes | 0.8 | cinematic | Trending Wikipedia articles with their lead sections, Guardian, Lemmy |
  | `tech-versus` | "X vs Y": two named things with optional icons, compared on 3 or 4 aspects in rows; each row lights up in turn and its right-hand cell arrives when the narrator reaches it | 1.0 | upbeat | Tech feeds; evergreen pairs (TCP vs UDP) need no source |
  | `myth-vs-fact` | 2 or 3 common beliefs: each shows MYTH, is struck through on its fact beat, and FACT appears beneath it; the final frame shows every myth crossed out above its fact | 1.0 | cinematic | Science and space records that state each fact; the topic step refuses a myth Reel without cited records |

- The "Instagram Post" workflow posts on its own: short scheduler ticks between 04:00 and 19:47 UTC fill the day's planned slots (two every day). GitHub fires only a few of the 48 daily ticks (about four a day, often late), so since 0.20.0 a Cloudflare cron in `scheduler/` also dispatches a tick every 20 minutes from 04:02 to 19:42 UTC, and a slot goes out within about 20 minutes of its planned time; GitHub's cron stays as a backup (see [the Cloudflare trigger](docs/operations.md#the-cloudflare-trigger-scheduler)). On top of that the owner can ask for a Reel at any time ("create one"): the workflow runs with a pillar and `post_now`, or the owner presses Run workflow on GitHub (it defaults to posting a `cool-stats` Reel now). See [Creating a Reel on demand](#creating-a-reel-on-demand). From 2026-10-24 to 2026-10-27 the workflow ran on demand alone and nothing posted for three days, so the schedule is back.
- Since 2026-10-29 the account posts finished videos from a private queue instead of generating them (`"video_source": "queue"` in `config.json`), after the generator posted the same Ballon d'Or story twice on 2026-10-28. The queue is a draft release, `reel-queue`, holding a `<slug>.mp4` and a `<slug>.json` (title, pillar, caption, hashtags, duration, cover frame, alt text, sources) per video; drafts and their assets are visible only to people with push access, so a video stays private until it posts. Each due slot or `post_now` run posts the oldest waiting pair (a `post_now` run can name a `slug` to post a timely video first; queued videos run 15 seconds to 3 minutes): the MP4 is checked with ffprobe against the Reel spec and its stated duration, uploaded and published through the same checkpoint, cap and gap (and, for a scheduled slot, the window), then both assets are renamed `posted-*`. A pair whose own files fail those checks on a whole download is renamed `*.failed-<stamp>`, never deleted, and the same run posts the next waiting pair (at most three are set aside between posts; see docs/operations.md). After a Reel is published, the same video is shared once as a Story when it is at most 60 seconds long (`share_to_story` in `config.json`); a Story that fails never affects the Reel, and it carries no link to it. An empty queue posts nothing. The videos are made outside this repository, with their facts checked there. Everything below about topics, scenes and rendering describes the `generate` mode, which stays in the code.
- Every run makes at most one Reel and still enforces the limits: at most two successful posts per UTC day, at least 180 minutes between actual successful publications, and scheduled slots only inside 04:00-20:00 UTC (an on-demand post may go out at any hour, since 2026-11-01); a run that would break one refuses with the reason. Meta's spam policy names automated high-frequency posting of repetitive content, so a near-zero-follower account stays well below it.
- Topics use category-relevant, source-balanced discovery. Available URLs, timestamps, publishers and excerpts travel into caption generation. Stat and timeline Reels require evidence that states numbers or dates; with none, the slot fails instead of inventing them.
- Every number, percentage, date and number word in a scene, and in its caption outside links and hashtags, must appear in the adapters' title or excerpt text (a stat must appear in the one record it cites). Content is schema-validated with up to two repair calls for a Reel scene (one for the topic step); if the caption is then the only thing still citing a number the sources do not contain, the sentences holding it are dropped, so only verified facts remain. Anything still ungrounded fails that attempt before rendering, and the run moves on (below). The "Source:" line on the last frame and in the caption is built from adapter metadata, not model text.
- Scenes are drawn as self-contained 1080x1920 SMIL SVGs: one type scale in `svg_kit.py` (hook 68-76 px, labels 44-48 px, details 32-34 px, takeaway 42-44 px, nothing under 32 px), every text color at least 4.5:1 and every mark at least 3:1 (also when dimmed), and all text inside the Reels safe area (x 60-1020, y 250-1600). The icon and the diagram carry each beat and the on-screen words stay short (Instagram shows Reels that are mostly text less); the full explanation is in the caption.
  - Icons come from a vendored set of 60 [Lucide](https://lucide.dev) icons (ISC, license in `src/media/svg/lucide/`). The model picks one allowed name per step, milestone or stat headline; an unknown name fails validation and triggers the one repair call. Step icons are 96 px or larger, in the accent color.
  - The hook is readable on the first frame and gets an entrance: each word brightens in turn while its line pops, under a kicker line and an underline sweep. A thin progress bar fills along the top of the safe area, the active step or milestone glows while earlier ones dim, and the last 2 seconds are an end card with the account's handle and "Follow for more facts". The handle is read live from the connected account (a read-only `INSTAGRAM_GET_USER_INFO` call) when the Reel is drawn, so renaming the account needs no code change; if the lookup fails, the card shows the follow line alone rather than a stale name.
  - Three looks (midnight blue, violet, amber, from the svg-forge themes) with their own kicker wording and icon tile shape. Each post takes the look after the last published post's (stored on its receipt), so consecutive posts never look the same.
  - The first second already shows the subject, not just a title: the stat visual starts at 0.4 s under the headline (the number counting, the ring filling, the bars growing), and the first step, milestone, row or myth card swings in at 0.7 s while the hook is still being read. On the account's first 14 Reels 80% of views left within three seconds (Instagram's `reels_skip_rate`, read 2026-10-24), and the opening frame was mostly empty.
  - 3D motion, all in SMIL and deterministic: behind every scene a perspective floor glides toward the viewer and wireframe cubes float up in three parallax layers, the near two turning in 3D (`svg_depth.py`, decoration below 50% opacity). Cards swing in on a hinge, icon tiles are coin-thick and lift while active, the big number extrudes toward the viewer when its count-up lands, the ring tilts up from lying flat, bars grow as solids with a lit top and end face, the line draws as a raised ribbon, and a myth card turns over on its fact beat (`svg_solid.py`). Text itself is never squashed or scaled down; only shapes turn.
  - The cover frame is set with `thumb_offset` to half a second into the final hold, so the profile grid shows the complete card instead of the opening frame. Each Reel runs 15 to 30 seconds: at least 15 s on one clock, narration lengthens beats to fit its lines, and a voice that would push a Reel past 30 s is read again faster (up to 1.25x, at most twice; a four-row comparison can still land near 31 s). Following the portfolio-react cover scenes, every scene has three flat layers: a faint dot lattice (6%) with one soft accent wash behind the hook, a ghost layer of waiting panels, connectors and nodes (3% fill, 10% hairline) visible from the first frame, and the lit beats on top; line draws and bar growth use an even travel easing while entrances use an ease-out.
- Headless Chrome renders the frames, ffmpeg encodes H.264 High, yuv420p, BT.709, 30 fps with +faststart, licensed music is baked in as AAC 48 kHz stereo with a fade that ends at the Reel's real length, and ffprobe checks the file before upload.
- Every SVG Reel is narrated when the voice model is present. A local [Kokoro](https://github.com/hexgrad/kokoro) voice (Apache-2.0 weights, run through [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) in its own locked Python 3.13 environment, `scripts/narrate.py`) reads the scene's own on-screen words, one line per beat: the hook, each step, milestone or stat line, and the takeaway. Each beat stretches to fit its line, the voice is normalized to -16 LUFS, the music dips under it (sidechain ducking), and the caption ends with "Narration: AI-generated voice." The voice never says a word or number that is not on screen, and any narration failure leaves the Reel music-only instead of skipping it. `NARRATION=false` turns it off; `NARRATION_VOICE` picks another Kokoro voice (default `af_heart`).
- The hook or stat headline may not open with a greeting, filler, a video preamble, "stop scrolling", a hashtag or an emoji, and the caption's first line must be one complete sentence under 125 characters, the part the feed shows before "... more". A stat Reel's headline and caption first line may not contain its figure, so the count-up stays the reveal (the account's three stat Reels that opened on their figure lost 87.5 to 100% of viewers in the first three seconds). Any of these problems gets the one repair call. Captions carry at most five hashtags, Instagram's cap since 2025-12-18.
- A post is a must (owner's ask, 2026-10-24): a failure before the publisher boundary (a scene still invalid, no audio, no browser or ffmpeg, a layout or render error, an upload error) fails only that attempt. The same run then tries the same pillar once more with a fresh topic, then the evergreen `tech-versus` and `tech-explainer` pillars, each claimed again under the daily cap, the minimum gap and the posting window (`src/slots/post_attempts.py`). An attempt that reached the publish checkpoint is never followed by another, and SVG Reels never fall back to photos. Since 2026-10-10, 9 of 12 failed runs had ended on a scene still invalid after its repair call with no second try that day.
- Instagram publication is checkpointed durably before the final API request. A missing response never causes blind automatic republishing.
- The carousel, single-image and Luma Reel formats remain in the code and tests as supported `content_format` values, but no configured pillar uses them.

## Architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/pipeline-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/diagrams/pipeline-light.svg">
  <img width="880" src="docs/diagrams/pipeline-light.svg" alt="The instagram-autopilot pipeline. The Instagram Post GitHub Actions workflow runs on a schedule between 04:00 and 20:00 UTC and on demand at any hour, when the owner asks to create one, and starts python -m src.main on the Actions runner. The runner claims the due slot, or the current minute on demand, on the autopilot-state branch (at most 2 posts a day, 180 minutes apart), fetches titles and excerpts from eight evidence sources (Google News, Guardian, Hacker News, Hugging Face, Product Hunt, GitHub search, Lemmy and Wikipedia) plus recent topics, and sends that evidence to Claude on Amazon Bedrock for a topic, then a scene and caption. A grounding gate checks every number against the sources, with two repair calls. The scene is drawn as a 1080x1920 SMIL SVG with a 3D depth layer, headless Chrome renders 30 fps frames, and ffmpeg encodes H.264 with Mixkit music and, optionally, Kokoro narration of the on-screen lines. An ffprobe check runs before any upload. The upload and publish step sends the MP4 to Cloudinary, writes a checkpoint to the autopilot-state branch before the final publish and the confirmed receipt after it, and asks Composio to create the Instagram container, wait on its status and publish it through the Graph API; Instagram fetches the video from the checked Cloudinary URL.">
</picture>

The spec behind the picture is [`docs/diagrams/pipeline.yaml`](docs/diagrams/pipeline.yaml), rendered with [orrery](https://github.com/Sagargupta16/orrery).

### Layout

```text
src/
  main.py          one scheduler run, and the CLI the workflow starts (python -m src.main)
  config/          environment settings, the config.json schema and its loader
  slots/           the day's plan, slot rules, the attempt chain, the publish checkpoint,
                   a slot filled from the Reel queue, the run summary
  adapters/        service clients: Bedrock, Cloudinary, Composio, the Reel queue, Meta places
    sources/       the eight evidence feeds (Google News, Guardian, Hacker News, Hugging Face,
                   Product Hunt, GitHub search, Lemmy, Wikipedia)
  content/         evidence, topics, captions, scenes and number grounding
  media/
    svg/           the SVG Reel kit, looks, depth layer, layouts and vendored Lucide icons
    video/         headless Chrome and ffmpeg rendering, ffprobe checks
    audio/         the music library, the audio bake and Kokoro narration
    photo/         the photo formats: Bedrock images, JPEG normalization, the Luma video
  flows/           one flow per format, from media to a confirmed media ID
  publishing/      Instagram actions through Composio: containers, readiness, publish
  state/           local and GitHub compare-and-swap storage for receipts
tests/             mirrors src/
scripts/           asset fetchers, the narration script, the sample renderer, requirements sync
prompts/           the Bedrock prompts, one topic and scene prompt per format
docs/              operations, the pipeline diagram, Composio schema notes, history/ (old plans)
```

The configured models are in `config.json`. The text model is Claude through Bedrock; the Stable Image Ultra and Luma Ray 2 entries serve the unused photo and Luma formats. X text is generated for reuse; this project does not publish to X.

## Local setup

Python 3.12 or newer and [uv](https://docs.astral.sh/uv/) are required. Rendering SVG Reels also needs Google Chrome or Chromium and `ffmpeg` with `ffprobe` on `PATH`.

```bash
uv sync --frozen
cp .env.example .env
# Configure credentials locally; never commit .env.
uv run --frozen python -m src.main --dry-run
```

Dry-run performs paid text generation and renders locally but **does not upload, publish, or write topic/audio/publication history**. It needs no due slot. Each SVG Reel preview folder under `output/dry-run/` holds `01.mp4`, `reel.svg`, `scene.json` (the scene plus its source records) and `caption.json`; the run outcome is saved as `output/run-summary.json`.

```bash
uv run --frozen python -m src.main --dry-run --pillar cool-stats   # preview one pillar
uv run --frozen python scripts/fetch_audio_catalog.py      # download the licensed music (gitignored)
uv run --frozen python scripts/fetch_voice_model.py        # download the narration voice (gitignored)
uv run --frozen python scripts/render_svg_reel_sample.py   # output/svg-reel-sample, no credentials needed
```

```bash
uv run --frozen python -m src.main                                     # Live: publishes a due slot if eligible
uv run --frozen python -m src.main --pillar history-timeline           # Live: a due slot, with this pillar
uv run --frozen python -m src.main --pillar tech-explainer --post-now  # Live: post now, any hour, if cap and gap allow
```

`--pillar` only changes which pillar fills a slot that is already due; it never creates a slot. `--post-now` (with `--pillar`) is the one exception: the current minute becomes the single slot for that run, at any hour of the UTC day, and still subject to the daily cap, the minimum gap, the ledger claim and the durable publishing checkpoint. It refuses with a reason when any of them would be broken.

Local publication records use `data/publication_state.json`. For the same account, all publishers must share the same state backend. Do not run an independent local ledger against an account managed by the GitHub deployment; configure the GitHub state backend when operating that deployment.

Dependencies are declared in `pyproject.toml` and locked in `uv.lock`. `requirements.txt` is a generated, pinned runtime-only export for pip consumers. Regenerate it after intentional dependency changes:

```bash
uv lock
uv export --frozen --no-dev --no-hashes --output-file requirements.txt
```

CI fails a PR whose `requirements.txt` differs from that export. Renovate edits `requirements.txt` as a plain pip file, so on its PRs the "Renovate lock sync" workflow runs `scripts/sync_requirements.sh` (it relocks each package whose pin disagrees with the export and exports the file again), pushes the result as `github-actions[bot]` and starts CI on it.

## GitHub Actions setup

The workflow runs only from `main`. It serializes publishers, uses a frozen runtime installation, and writes durable state to the dedicated `autopilot-state` branch with the workflow token. State is checkpointed during execution; it does not depend on a final history commit step. The branch is created automatically on first use, provided the repository allows the workflow token to write contents.

Required repository secrets:

| Secret | Purpose |
| --- | --- |
| `AWS_BEARER_TOKEN_BEDROCK` | Bedrock text/image/video generation |
| `AWS_REGION` | Model region; workflow fallback is `us-west-2` |
| `COMPOSIO_API_KEY` | Composio v3 credentials |
| `COMPOSIO_CONNECTED_ACCOUNT_ID` | Connected Instagram account |
| `COMPOSIO_USER_ID` | Composio user |
| `INSTAGRAM_USER_ID` | Instagram Business/Creator account |
| `CLOUDINARY_CLOUD_NAME` | Public media hosting tenant |
| `CLOUDINARY_API_KEY` | Upload credentials |
| `CLOUDINARY_API_SECRET` | Upload credentials |

Optional: `META_USER_ACCESS_TOKEN` for location lookup, `GUARDIAN_API_KEY` for that discovery source (the public `test` key is rejected), and the Luma credentials described below. `NICHE`, `CONTENT_TYPES` and `ALLOW_SILENT_REELS` may be set as repository variables.

**Run workflow** accepts `dry_run`, `pillar` (a choice of the five pillars, default `cool-stats`) and `post_now` (default on) in addition to the reconciliation inputs. The workflow installs `ffmpeg` with `scripts/install_ffmpeg.sh` (each `apt-get` try is time-boxed and retried three times, and a retry skips the runner's Azure mirror for Canonical's archive; a stalled mirror once hung it for 19 minutes) and uses the runner's preinstalled Google Chrome; a missing browser is reported as a warning and SVG Reels are skipped.

### Creating a Reel on demand

Besides its scheduled slots, the workflow posts a Reel whenever it is dispatched with a pillar and `post_now`, at any hour; the daily cap and the 180-minute gap still apply and refuse with a reason. Only scheduled slots keep the 04:00-20:00 UTC window:

```bash
gh workflow run daily-post.yml --repo Sagargupta16/instagram-autopilot --ref main -f pillar=myth-vs-fact -f post_now=true
```

Add `-f dry_run=true` for a preview instead: the run renders the Reel and uploads it as the `instagram-run-*` artifact without posting. In a Claude Code session in this repository, "create one" (optionally naming a pillar) runs that command, watches the run and reports the published Reel; see CLAUDE.md.

The existing `data/posted_topics.json` is migrated without inventing media IDs for legacy posts. New state retains recent attempt history, captions, source evidence, alt text, container IDs, media IDs, and timestamps. Full editorial metadata is kept for the latest 30 resolved receipts; older receipts retain their publication IDs and timestamps until pruning after 90 days. Unresolved publication attempts are retained.

Run summaries distinguish `published`, `preview`, `skipped`, `failed`, and `needs_reconciliation`. Provider failures exit unsuccessfully. Preparation attempts are limited to three per slot to bound repeated generation costs.

## Recovery

A failure before publication can retry on a later tick. A failure after the durable publication checkpoint is treated as uncertain, and further publication pauses until the outcome is reconciled.

Open the state receipt, check the actual Instagram account, then use **Run workflow**:

- `resolve_slot`: the exact receipt key, such as `2026-09-20|12:00|food-editorial-carousel`.
- If it published, supply the confirmed `media_id`.
- If it did not publish, explicitly select `confirm_not_published`.

Reconciliation updates state only; it does not publish a post. See [operations](docs/operations.md) for failure handling and limitations.

## Audio and Reels

SVG Reels need licensed local audio, or `ALLOW_SILENT_REELS=true` (a repository variable for the workflow, an environment setting locally). Muted Reels are shown less, so the shipped setup bakes music into every Reel:

- `assets/audio/catalog.json` (tracked) lists 15 [Mixkit](https://mixkit.co/free-stock-music/) tracks, five each for chill, upbeat and cinematic, with title, artist, listing page, direct download URL, duration and the sha256 of the file. The [Mixkit Stock Music Free License](https://mixkit.co/license/#musicFree) allows "Social Media video posts" and asks for no attribution. It forbids registering the tracks with a rights-management service (Content ID or similar), remixing them into music-only releases, and redistributing the files.
- `scripts/fetch_audio_catalog.py` (standard library only) downloads the catalog into `assets/audio/<theme>/`, keeps a file only when its sha256 matches, and writes `assets/audio/catalog_manifest.json` with the entries the picker reads. **Both are gitignored: this public repository never commits audio.** The publishing and CI workflows restore them from a cache keyed on the catalog and the script and run the fetch only on a cache miss; a failed download never fails the run.
- Instagram's audio name stays "Original audio": no `audio_name` is sent with a Reel.

The committed `assets/audio/audio_manifest.json` stays valid and empty for hand-curated entries. The curator supports chill, upbeat, cinematic, ambient, and energetic. Existing compatible downloaded tracks can be explicitly imported:

```bash
uv run --frozen python scripts/curate_audio.py --import-legacy assets/audio/manifest.json
```

The importer validates paths, files, schema, and attribution without downloading anything. Required music attribution (for example CC BY tracks) is included in the Reel caption; Mixkit tracks need none. Dry-run never records audio usage or uploads the result.

The Luma Reel format (`content_format: reel`, unused by the shipped pillars) additionally needs `S3_VIDEO_BUCKET` as an `s3://bucket/prefix/` in the model region and AWS IAM credentials (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, optional `AWS_SESSION_TOKEN`) with read access to generated S3 objects. Bedrock continues using bearer-token authentication; IAM is used only for S3 retrieval.

## Tests

```bash
uv run --frozen python scripts/check.py
```

It runs lint, formatting, the tests with branch coverage, and compares `requirements.txt` with the lock export.

Tests use dummy credentials, disable `.env` loading, and block network connections. CI runs the suite on Python 3.12 and 3.14, requires at least 80% combined statement/branch coverage, and fails on lint, formatting, test, or lock-export drift. Separate CI jobs, one per pillar and run in parallel, each render one sample Reel with real Chrome and ffmpeg on the Ubuntu runner (each in a different look, with music baked in when the audio library is available and narrated when the voice model is), check it with ffprobe, and upload the MP4 and four frames of it (hook entrance, middle, cover frame, end card); the stat job also renders a cover still of every sample in every look. A final job merges them into the `svg-reel-sample` artifact, one folder per sample. A real-render test runs locally when Chrome and ffmpeg are present and is skipped otherwise. Mocked tests do not prove a live account's authorization or provider availability.

## Cost and content quality

SVG Reels make no image or video model calls: each attempt costs two Bedrock text calls (topic, then caption and scene), plus at most one repair call for the topic and two for the scene; a post that needs its fallback attempts costs up to four times that. Rendering runs on the Actions runner; a 21-second Reel is 630 frames. Two posts a day at most keeps render minutes and Cloudinary video storage low. For the unused photo formats, five images per post at the former README assumption of $0.14/image would be about $0.70 per post; that is arithmetic, not a current AWS price quote.

Grounding checks that each number appears in the fetched text; it does not prove the source is right, and a headline can be thin. The count-up animation briefly shows intermediate values on its way to the sourced figure. Inspect saved previews when changing editorial direction. There is no automated engagement-measurement loop, and the application does not claim an empirically optimal posting time or guaranteed growth.

## License

[MIT](LICENSE)
