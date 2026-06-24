#!/usr/bin/env python3
"""
Fetch YouTube video transcripts for B2B SaaS content strategy research.

Uses youtube-transcript-api to pull captions and saves plain-text files to
research/youtube-transcriptions/.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    NoTranscriptFound,
    TranscriptsDisabled,
    VideoUnavailable,
)

OUTPUT_DIR = Path(__file__).resolve().parent / "research" / "youtube-transcriptions"

# One real B2B SaaS video per curated source channel (see research/sources.md)
VIDEOS: list[dict[str, str]] = [
    {
        "id": "NY3y0V9UDwM",
        "channel": "Ahrefs",
        "title": "YouTube SEO Tips to Rank Your Videos #1",
    },
    {
        "id": "FlmCzEst9yQ",
        "channel": "HubSpot",
        "title": "How to Build a Marketing Plan That's Guaranteed to Deliver ROI",
    },
    {
        "id": "N4Q-Rj0qqeg",
        "channel": "Slidebean",
        "title": "Subscription / SaaS Financial Model Tutorial",
    },
    {
        "id": "RO2ifYXL5d0",
        "channel": "TK Kader",
        "title": "Best SaaS Marketing Strategies For 2026",
    },
    {
        "id": "Sxn1ji7vYzU",
        "channel": "MicroConf",
        "title": "If I Started SaaS in 2026, Here's My B2B Content Strategy for $1M ARR",
    },
    {
        "id": "XcpG3aJkB5w",
        "channel": "Refine Labs",
        "title": "How to improve Demand Gen for your SaaS business (Chris Walker)",
    },
    {
        "id": "lFX0n3uYTkw",
        "channel": "Nathan Latka",
        "title": "$1M in 3 Months Selling AI Agents?",
    },
    {
        "id": "8ktEWz0HX3s",
        "channel": "Single Grain",
        "title": "Real World AI Marketing Hacks To Deploy NOW (Important)",
    },
    {
        "id": "Rd3YwdRDSWQ",
        "channel": "ProductLed",
        "title": "Product-Led Growth: Review From the Author",
    },
    {
        "id": "7NCYhKxlSt8",
        "channel": "Gillian Perkins",
        "title": "The NEW YouTube Strategy Dominating in 2026",
    },
]


def slugify(text: str) -> str:
    """Create a filesystem-safe slug from video title."""
    slug = "".join(c if c.isalnum() else "-" for c in text.lower())
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug.strip("-")[:80]


def fetch_transcript(video_id: str) -> list[dict]:
    """Return transcript snippets for a video, preferring English."""
    api = YouTubeTranscriptApi()

    try:
        fetched = api.fetch(video_id, languages=["en", "en-US", "en-GB"])
        return fetched.to_raw_data()
    except NoTranscriptFound:
        transcript_list = api.list(video_id)
        transcript = transcript_list.find_generated_transcript(["en"])
        return transcript.fetch().to_raw_data()


def format_transcript(snippets: list[dict]) -> str:
    """Join transcript snippets into readable plain text."""
    lines = [snippet.get("text", "").strip() for snippet in snippets]
    return "\n".join(line for line in lines if line)


def save_transcript(video: dict[str, str], text: str) -> Path:
    """Write transcript and metadata to the output directory."""
    slug = slugify(video["title"])
    base_name = f"{video['channel'].lower().replace(' ', '-')}_{slug}_{video['id']}"

    txt_path = OUTPUT_DIR / f"{base_name}.txt"
    meta_path = OUTPUT_DIR / f"{base_name}.meta.json"

    header = (
        f"# {video['title']}\n"
        f"# Channel: {video['channel']}\n"
        f"# Video ID: {video['id']}\n"
        f"# URL: https://www.youtube.com/watch?v={video['id']}\n"
        f"{'=' * 72}\n\n"
    )
    txt_path.write_text(header + text, encoding="utf-8")

    meta_path.write_text(
        json.dumps(
            {
                "video_id": video["id"],
                "channel": video["channel"],
                "title": video["title"],
                "url": f"https://www.youtube.com/watch?v={video['id']}",
                "transcript_file": txt_path.name,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    return txt_path


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    success_count = 0
    failures: list[str] = []

    print(f"Saving transcripts to: {OUTPUT_DIR}\n")

    for video in VIDEOS:
        video_id = video["id"]
        label = f"{video['channel']} — {video['title']}"
        print(f"Fetching: {label}")

        try:
            snippets = fetch_transcript(video_id)
            text = format_transcript(snippets)
            path = save_transcript(video, text)
            print(f"  Saved: {path.name} ({len(text.splitlines())} lines)\n")
            success_count += 1
        except VideoUnavailable:
            failures.append(f"{video_id}: video unavailable")
            print("  Error: video unavailable\n")
        except TranscriptsDisabled:
            failures.append(f"{video_id}: transcripts disabled")
            print("  Error: transcripts disabled\n")
        except NoTranscriptFound:
            failures.append(f"{video_id}: no transcript found")
            print("  Error: no transcript found\n")
        except Exception as exc:  # noqa: BLE001 — surface API errors per video
            failures.append(f"{video_id}: {exc}")
            print(f"  Error: {exc}\n")

    print(f"Done. {success_count}/{len(VIDEOS)} transcripts saved.")

    if failures:
        print("\nFailures:")
        for msg in failures:
            print(f"  - {msg}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
