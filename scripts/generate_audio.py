#!/usr/bin/env python3
"""
Generate podcast audio from script using Edge TTS (free, no API key).
Uses ffmpeg for audio concatenation (no pydub/audioop needed).
"""

import asyncio
import json
import re
import subprocess
from datetime import datetime
from pathlib import Path

import edge_tts

ROOT = Path(__file__).parent.parent

# Edge TTS voices - these sound natural and are free
VOICES = {
    "ALEX": "en-US-GuyNeural",      # Male voice
    "SAM": "en-US-JennyNeural",     # Female voice
}


def load_script(topic_id: str, date_str: str) -> str:
    """Load the podcast script."""
    script_file = ROOT / "output" / date_str / f"{topic_id}_script.txt"
    with open(script_file) as f:
        return f.read()


def parse_script(script: str) -> list[dict]:
    """Parse script into speaker segments."""
    segments = []

    # Match patterns like "ALEX:" or "SAM:"
    pattern = r"(ALEX|SAM):\s*(.+?)(?=(?:ALEX|SAM):|$)"
    matches = re.findall(pattern, script, re.DOTALL | re.IGNORECASE)

    for speaker, text in matches:
        text = text.strip()
        if text:
            segments.append({
                "speaker": speaker.upper(),
                "text": text
            })

    return segments


async def synthesize_segment(text: str, voice: str, output_path: Path):
    """Synthesize a single segment using Edge TTS."""
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(str(output_path))


async def generate_all_segments(segments: list[dict], temp_dir: Path) -> list[Path]:
    """Generate audio for all segments."""
    tasks = []
    output_files = []

    for i, segment in enumerate(segments):
        speaker = segment["speaker"]
        text = segment["text"]
        voice = VOICES.get(speaker, VOICES["ALEX"])
        output_file = temp_dir / f"segment_{i:03d}.mp3"
        output_files.append(output_file)

        print(f"  [{i+1}/{len(segments)}] {speaker}: {text[:50]}...")
        tasks.append(synthesize_segment(text, voice, output_file))

    # Run all TTS tasks concurrently (much faster)
    await asyncio.gather(*tasks)

    return output_files


def combine_audio_ffmpeg(segment_files: list[Path], output_file: Path, temp_dir: Path):
    """Combine all audio segments using ffmpeg."""
    # Create a file list for ffmpeg concat
    list_file = temp_dir / "filelist.txt"

    # Create silence file for pauses (400ms)
    silence_file = temp_dir / "silence.mp3"
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
        "-t", "0.4", "-q:a", "9", str(silence_file)
    ], capture_output=True)

    # Write file list with silence between segments
    with open(list_file, "w") as f:
        for i, seg_file in enumerate(segment_files):
            f.write(f"file '{seg_file.absolute()}'\n")
            if i < len(segment_files) - 1:  # Don't add silence after last segment
                f.write(f"file '{silence_file.absolute()}'\n")

    # Concatenate all files
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(list_file), "-c:a", "libmp3lame", "-b:a", "192k",
        str(output_file)
    ], capture_output=True)


def get_audio_duration(file_path: Path) -> float:
    """Get audio duration in seconds using ffprobe."""
    result = subprocess.run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(file_path)
    ], capture_output=True, text=True)
    return float(result.stdout.strip())


def generate_podcast_audio(topic_id: str, date_str: str) -> Path:
    """Generate full podcast audio from script."""
    # Load and parse script
    script = load_script(topic_id, date_str)
    segments = parse_script(script)

    print(f"Generating audio for {len(segments)} segments...")

    # Create temp directory for segments
    output_dir = ROOT / "output" / date_str
    output_dir.mkdir(parents=True, exist_ok=True)
    temp_dir = output_dir / "temp_audio"
    temp_dir.mkdir(exist_ok=True)

    # Generate all segments
    segment_files = asyncio.run(generate_all_segments(segments, temp_dir))

    # Combine into final podcast
    print("Combining audio segments...")
    output_file = output_dir / f"{topic_id}_podcast.mp3"
    combine_audio_ffmpeg(segment_files, output_file, temp_dir)

    # Cleanup temp files
    for f in temp_dir.iterdir():
        f.unlink()
    temp_dir.rmdir()

    return output_file


def main(topic_id: str = "ai-dev-tools", date_str: str = None):
    """Main entry point."""
    if date_str is None:
        date_str = datetime.now().strftime("%Y-%m-%d")

    print(f"Generating podcast audio")
    print(f"  Topic: {topic_id}")
    print(f"  Date: {date_str}")
    print("-" * 40)

    output_file = generate_podcast_audio(topic_id, date_str)

    print("-" * 40)
    print(f"Podcast saved to {output_file}")

    # Get duration and file size
    duration_secs = get_audio_duration(output_file)
    duration_mins = duration_secs / 60
    size_mb = output_file.stat().st_size / (1024 * 1024)
    print(f"Duration: {duration_mins:.1f} minutes")
    print(f"File size: {size_mb:.2f} MB")

    return output_file


if __name__ == "__main__":
    import sys
    topic = sys.argv[1] if len(sys.argv) > 1 else "ai-dev-tools"
    date = sys.argv[2] if len(sys.argv) > 2 else None
    main(topic, date)
