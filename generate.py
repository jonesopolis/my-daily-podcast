#!/usr/bin/env python3
"""
Main CLI runner for generating daily podcast episodes.

Usage:
    python generate.py                    # Generate today's episode for default topic
    python generate.py ai-dev-tools       # Generate for specific topic
    python generate.py --aggregate-only   # Only fetch news, don't generate audio
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent / "scripts"))

from aggregate import main as aggregate_main
from generate_script import main as script_main
from generate_audio import main as audio_main
from generate_feed import main as feed_main


def main():
    parser = argparse.ArgumentParser(
        description="Generate your daily AI news podcast"
    )
    parser.add_argument(
        "topic",
        nargs="?",
        default="ai-dev-tools",
        help="Topic ID to generate podcast for (default: ai-dev-tools)"
    )
    parser.add_argument(
        "--aggregate-only",
        action="store_true",
        help="Only aggregate news, don't generate script or audio"
    )
    parser.add_argument(
        "--script-only",
        action="store_true",
        help="Generate script but not audio"
    )
    parser.add_argument(
        "--date",
        default=None,
        help="Date to generate for (YYYY-MM-DD format, default: today)"
    )

    args = parser.parse_args()

    date_str = args.date or datetime.now().strftime("%Y-%m-%d")

    print("=" * 50)
    print(f"  MY DAILY PODCAST GENERATOR")
    print(f"  Topic: {args.topic}")
    print(f"  Date: {date_str}")
    print("=" * 50)
    print()

    # Step 1: Aggregate news
    print("STEP 1: Aggregating news...")
    print("-" * 40)
    aggregate_main(args.topic)
    print()

    if args.aggregate_only:
        print("Done (aggregate only mode)")
        return

    # Step 2: Generate script
    print("STEP 2: Generating podcast script...")
    print("-" * 40)
    script_main(args.topic, date_str)
    print()

    if args.script_only:
        print("Done (script only mode)")
        return

    # Step 3: Generate audio
    print("STEP 3: Generating audio...")
    print("-" * 40)
    audio_main(args.topic, date_str)
    print()

    # Step 4: Update RSS feed
    print("STEP 4: Updating RSS feed...")
    print("-" * 40)
    feed_main(args.topic)
    print()

    print("=" * 50)
    print("  DONE!")
    print(f"  Your podcast is ready at:")
    print(f"  output/{date_str}/{args.topic}_podcast.mp3")
    print("=" * 50)


if __name__ == "__main__":
    main()
