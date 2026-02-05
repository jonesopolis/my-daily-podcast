#!/usr/bin/env python3
"""
Aggregate news from configured sources for a given topic.
"""

import json
import os
import re
import requests
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
import feedparser

# Project root
ROOT = Path(__file__).parent.parent


def load_sources(topic_id: str) -> dict:
    """Load source configuration for a topic."""
    sources_file = ROOT / "sources" / f"{topic_id}.json"
    with open(sources_file) as f:
        return json.load(f)


def fetch_hacker_news(source: dict, max_items: int = 30) -> list[dict]:
    """Fetch and filter Hacker News top stories."""
    stories = []
    keywords = [kw.lower() for kw in source.get("filter_keywords", [])]

    # Get top story IDs
    resp = requests.get(source["url"], timeout=10)
    story_ids = resp.json()[:100]  # Check top 100

    for story_id in story_ids:
        if len(stories) >= max_items:
            break

        item_url = f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json"
        item = requests.get(item_url, timeout=10).json()

        if not item or item.get("type") != "story":
            continue

        title = item.get("title", "").lower()

        # Check if any keyword matches
        if any(kw in title for kw in keywords):
            stories.append({
                "source": "Hacker News",
                "title": item.get("title"),
                "url": item.get("url", f"https://news.ycombinator.com/item?id={story_id}"),
                "score": item.get("score", 0),
                "comments": item.get("descendants", 0),
                "timestamp": datetime.fromtimestamp(item.get("time", 0)).isoformat(),
            })

    return stories


def fetch_rss(source: dict, max_items: int = 10) -> list[dict]:
    """Fetch items from an RSS feed."""
    stories = []

    # Fetch with proper headers (some feeds block default feedparser UA)
    headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
    resp = requests.get(source["url"], headers=headers, timeout=10)
    feed = feedparser.parse(resp.text)

    for entry in feed.entries[:max_items]:
        # Get published date
        published = None
        if hasattr(entry, "published_parsed") and entry.published_parsed:
            published = datetime(*entry.published_parsed[:6]).isoformat()

        stories.append({
            "source": source["name"],
            "title": entry.get("title", ""),
            "url": entry.get("link", ""),
            "summary": entry.get("summary", "")[:500] if entry.get("summary") else "",
            "timestamp": published,
        })

    return stories


def fetch_reddit(source: dict) -> list[dict]:
    """Fetch top posts from a subreddit."""
    stories = []
    subreddit = source["subreddit"]
    sort = source.get("sort", "hot")
    limit = source.get("limit", 10)

    url = f"https://www.reddit.com/r/{subreddit}/{sort}.json?limit={limit}"
    headers = {"User-Agent": "DailyPodcast/1.0"}

    resp = requests.get(url, headers=headers, timeout=10)
    data = resp.json()

    for post in data.get("data", {}).get("children", []):
        post_data = post["data"]
        stories.append({
            "source": f"Reddit r/{subreddit}",
            "title": post_data.get("title"),
            "url": f"https://reddit.com{post_data.get('permalink')}",
            "score": post_data.get("score", 0),
            "comments": post_data.get("num_comments", 0),
            "timestamp": datetime.fromtimestamp(post_data.get("created_utc", 0)).isoformat(),
        })

    return stories


def aggregate_news(topic_id: str) -> dict:
    """Aggregate news from all sources for a topic."""
    config = load_sources(topic_id)
    all_stories = []
    errors = []

    for source in config["sources"]:
        source_type = source.get("type")
        source_name = source.get("name")

        print(f"  Fetching from {source_name}...")

        try:
            if source_type == "api" and "hacker-news" in source.get("url", ""):
                stories = fetch_hacker_news(source)
            elif source_type == "rss":
                stories = fetch_rss(source)
            elif source_type == "reddit":
                stories = fetch_reddit(source)
            else:
                print(f"    Skipping {source_name} (type '{source_type}' not implemented)")
                continue

            all_stories.extend(stories)
            print(f"    Found {len(stories)} items")

        except Exception as e:
            error_msg = f"Error fetching {source_name}: {e}"
            print(f"    {error_msg}")
            errors.append(error_msg)

    # Sort by score/relevance (HN and Reddit have scores)
    all_stories.sort(key=lambda x: x.get("score", 0), reverse=True)

    return {
        "topic": topic_id,
        "generated_at": datetime.now().isoformat(),
        "story_count": len(all_stories),
        "stories": all_stories,
        "errors": errors,
    }


def save_aggregated_news(topic_id: str, data: dict) -> Path:
    """Save aggregated news to output directory."""
    date_str = datetime.now().strftime("%Y-%m-%d")
    output_dir = ROOT / "output" / date_str
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / f"{topic_id}_raw.json"
    with open(output_file, "w") as f:
        json.dump(data, f, indent=2)

    return output_file


def main(topic_id: str = "ai-dev-tools"):
    """Main entry point."""
    print(f"Aggregating news for: {topic_id}")
    print("-" * 40)

    data = aggregate_news(topic_id)
    output_file = save_aggregated_news(topic_id, data)

    print("-" * 40)
    print(f"Saved {data['story_count']} stories to {output_file}")

    if data["errors"]:
        print(f"Warnings: {len(data['errors'])} source(s) had errors")

    return output_file


if __name__ == "__main__":
    import sys
    topic = sys.argv[1] if len(sys.argv) > 1 else "ai-dev-tools"
    main(topic)
