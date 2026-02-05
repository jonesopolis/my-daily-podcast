#!/usr/bin/env python3
"""
Generate a two-host podcast script from aggregated news.
"""

import json
import os
from datetime import datetime
from pathlib import Path

import anthropic

ROOT = Path(__file__).parent.parent

SYSTEM_PROMPT = """You are a podcast script writer. You create engaging, conversational scripts for a two-host daily tech news podcast.

The hosts are:
- Alex: Enthusiastic, asks good questions, brings up practical implications
- Sam: More analytical, provides context and deeper insights

Guidelines:
- Keep it conversational and natural - these are two friends discussing tech
- Include brief reactions like "Oh interesting" or "Right, right" to make it flow
- Don't just list news - discuss WHY things matter
- Add light humor where appropriate but don't force it
- Each host should speak in 2-4 sentence chunks typically
- Total script should be {duration} minutes when read aloud (~150 words per minute)
- Start with a brief energetic intro, end with a quick wrap-up
- Focus on the most interesting 3-5 stories, don't try to cover everything

Output format - use exactly this format for TTS parsing:
ALEX: [dialogue]
SAM: [dialogue]
"""

USER_PROMPT = """Today is {date}. Here are today's top stories about {topic}:

{stories}

Write a {duration}-minute podcast script discussing the most interesting developments. Focus on what matters to developers and why these stories are significant."""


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


def load_aggregated_news(topic_id: str, date_str: str) -> dict:
    """Load the aggregated news for a topic and date."""
    news_file = ROOT / "output" / date_str / f"{topic_id}_raw.json"
    with open(news_file) as f:
        return json.load(f)


def format_stories_for_prompt(news_data: dict, max_stories: int = 15) -> str:
    """Format stories for the LLM prompt."""
    lines = []
    for i, story in enumerate(news_data["stories"][:max_stories], 1):
        source = story.get("source", "Unknown")
        title = story.get("title", "No title")
        summary = story.get("summary", "")
        score = story.get("score")

        line = f"{i}. [{source}] {title}"
        if score:
            line += f" (score: {score})"
        if summary:
            # Truncate long summaries
            summary = summary[:300] + "..." if len(summary) > 300 else summary
            line += f"\n   Summary: {summary}"
        lines.append(line)

    return "\n\n".join(lines)


def generate_script(topic_id: str, date_str: str) -> str:
    """Generate podcast script using Claude."""
    settings = load_settings()
    interest = load_interest(topic_id)
    news_data = load_aggregated_news(topic_id, date_str)

    duration = interest["podcast_style"]["duration_minutes"]

    # Initialize Anthropic client
    client = anthropic.Anthropic()  # Uses ANTHROPIC_API_KEY env var

    stories_text = format_stories_for_prompt(news_data)

    print(f"Generating {duration}-minute script for {topic_id}...")
    print(f"  Using {len(news_data['stories'])} stories as input")

    message = client.messages.create(
        model=settings["llm"]["model"],
        max_tokens=settings["llm"]["max_tokens"],
        system=SYSTEM_PROMPT.format(duration=duration),
        messages=[
            {
                "role": "user",
                "content": USER_PROMPT.format(
                    date=date_str,
                    topic=interest["name"],
                    duration=duration,
                    stories=stories_text
                )
            }
        ]
    )

    script = message.content[0].text
    return script


def save_script(topic_id: str, date_str: str, script: str) -> Path:
    """Save the generated script."""
    output_dir = ROOT / "output" / date_str
    output_dir.mkdir(parents=True, exist_ok=True)

    script_file = output_dir / f"{topic_id}_script.txt"
    with open(script_file, "w") as f:
        f.write(script)

    return script_file


def main(topic_id: str = "ai-dev-tools", date_str: str = None):
    """Main entry point."""
    if date_str is None:
        date_str = datetime.now().strftime("%Y-%m-%d")

    print(f"Generating podcast script")
    print(f"  Topic: {topic_id}")
    print(f"  Date: {date_str}")
    print("-" * 40)

    script = generate_script(topic_id, date_str)
    output_file = save_script(topic_id, date_str, script)

    print("-" * 40)
    print(f"Script saved to {output_file}")

    # Show word count estimate
    word_count = len(script.split())
    est_minutes = word_count / 150
    print(f"Word count: {word_count} (~{est_minutes:.1f} minutes)")

    return output_file


if __name__ == "__main__":
    import sys
    topic = sys.argv[1] if len(sys.argv) > 1 else "ai-dev-tools"
    date = sys.argv[2] if len(sys.argv) > 2 else None
    main(topic, date)
