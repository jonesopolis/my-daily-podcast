#!/usr/bin/env python3
"""
Generate RSS feed for the podcast.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from email.utils import formatdate
import time

ROOT = Path(__file__).parent.parent


def load_settings() -> dict:
    """Load application settings."""
    with open(ROOT / "config" / "settings.json") as f:
        return json.load(f)


def load_interest(topic_id: str) -> dict:
    """Load interest configuration."""
    with open(ROOT / "config" / "interests.json") as f:
        config = json.load(f)
    for interest in config["interests"]:
        if interest["id"] == topic_id:
            return interest
    raise ValueError(f"Topic not found: {topic_id}")


def get_episode_dates(topic_id: str) -> list[str]:
    """Get all dates that have podcast episodes."""
    output_dir = ROOT / "output"
    dates = []

    if not output_dir.exists():
        return dates

    for date_dir in sorted(output_dir.iterdir(), reverse=True):
        if date_dir.is_dir():
            podcast_file = date_dir / f"{topic_id}_podcast.mp3"
            if podcast_file.exists():
                dates.append(date_dir.name)

    return dates


def generate_rss_feed(topic_id: str) -> str:
    """Generate RSS feed XML."""
    settings = load_settings()
    interest = load_interest(topic_id)
    rss_config = settings["rss"]

    base_url = rss_config["base_url"]
    episode_dates = get_episode_dates(topic_id)

    # Build items
    items = []
    for date_str in episode_dates:
        podcast_file = ROOT / "output" / date_str / f"{topic_id}_podcast.mp3"
        file_size = podcast_file.stat().st_size

        # Parse date for RFC 2822 format
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        pub_date = formatdate(time.mktime(dt.timetuple()))

        episode_url = f"{base_url}/output/{date_str}/{topic_id}_podcast.mp3"

        item = f"""    <item>
      <title>{interest['name']} - {date_str}</title>
      <description>Daily briefing on {interest['name'].lower()} for {date_str}</description>
      <pubDate>{pub_date}</pubDate>
      <enclosure url="{episode_url}" length="{file_size}" type="audio/mpeg"/>
      <guid isPermaLink="true">{episode_url}</guid>
    </item>"""
        items.append(item)

    items_xml = "\n".join(items)

    # Build full feed
    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">
  <channel>
    <title>{rss_config['title']}</title>
    <description>{rss_config['description']}</description>
    <link>{base_url}</link>
    <language>en-us</language>
    <lastBuildDate>{formatdate()}</lastBuildDate>
    <itunes:author>My Daily Podcast</itunes:author>
    <itunes:summary>{rss_config['description']}</itunes:summary>
    <itunes:category text="Technology"/>
{items_xml}
  </channel>
</rss>"""

    return feed


def save_feed(topic_id: str, feed_xml: str) -> Path:
    """Save the RSS feed."""
    output_file = ROOT / "feed.xml"
    with open(output_file, "w") as f:
        f.write(feed_xml)
    return output_file


def main(topic_id: str = "ai-dev-tools"):
    """Main entry point."""
    print(f"Generating RSS feed for: {topic_id}")
    print("-" * 40)

    feed_xml = generate_rss_feed(topic_id)
    output_file = save_feed(topic_id, feed_xml)

    episode_count = len(get_episode_dates(topic_id))
    print(f"Feed generated with {episode_count} episode(s)")
    print(f"Saved to {output_file}")

    return output_file


if __name__ == "__main__":
    import sys
    topic = sys.argv[1] if len(sys.argv) > 1 else "ai-dev-tools"
    main(topic)
