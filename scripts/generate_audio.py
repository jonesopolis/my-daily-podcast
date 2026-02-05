#!/usr/bin/env python3
"""
Generate podcast audio from script using Google Cloud Text-to-Speech.
"""

import json
import re
import os
from datetime import datetime
from pathlib import Path
from io import BytesIO

from google.cloud import texttospeech
from pydub import AudioSegment

ROOT = Path(__file__).parent.parent


def load_settings() -> dict:
    """Load application settings."""
    with open(ROOT / "config" / "settings.json") as f:
        return json.load(f)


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


def synthesize_speech(text: str, voice_config: dict, client: texttospeech.TextToSpeechClient) -> bytes:
    """Synthesize speech for a single text segment."""
    synthesis_input = texttospeech.SynthesisInput(text=text)

    voice = texttospeech.VoiceSelectionParams(
        language_code="en-US",
        name=voice_config["name"]
    )

    audio_config = texttospeech.AudioConfig(
        audio_encoding=texttospeech.AudioEncoding.MP3,
        speaking_rate=voice_config.get("speaking_rate", 1.0),
        pitch=voice_config.get("pitch", 0)
    )

    response = client.synthesize_speech(
        input=synthesis_input,
        voice=voice,
        audio_config=audio_config
    )

    return response.audio_content


def generate_podcast_audio(topic_id: str, date_str: str) -> Path:
    """Generate full podcast audio from script."""
    settings = load_settings()
    tts_config = settings["tts"]["google"]

    # Voice mapping
    voices = {
        "ALEX": tts_config["voice_1"],
        "SAM": tts_config["voice_2"],
    }

    # Load and parse script
    script = load_script(topic_id, date_str)
    segments = parse_script(script)

    print(f"Generating audio for {len(segments)} segments...")

    # Initialize Google TTS client
    client = texttospeech.TextToSpeechClient()

    # Generate audio for each segment
    audio_segments = []
    for i, segment in enumerate(segments):
        speaker = segment["speaker"]
        text = segment["text"]

        print(f"  [{i+1}/{len(segments)}] {speaker}: {text[:50]}...")

        voice_config = voices.get(speaker, voices["ALEX"])
        audio_bytes = synthesize_speech(text, voice_config, client)

        # Convert to pydub AudioSegment
        audio_segment = AudioSegment.from_mp3(BytesIO(audio_bytes))
        audio_segments.append(audio_segment)

        # Add small pause between speakers (300ms)
        pause = AudioSegment.silent(duration=300)
        audio_segments.append(pause)

    # Combine all segments
    print("Combining audio segments...")
    combined = AudioSegment.empty()
    for seg in audio_segments:
        combined += seg

    # Export final audio
    output_dir = ROOT / "output" / date_str
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"{topic_id}_podcast.mp3"

    combined.export(output_file, format="mp3", bitrate="192k")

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

    # Get file size
    size_mb = output_file.stat().st_size / (1024 * 1024)
    print(f"File size: {size_mb:.2f} MB")

    return output_file


if __name__ == "__main__":
    import sys
    topic = sys.argv[1] if len(sys.argv) > 1 else "ai-dev-tools"
    date = sys.argv[2] if len(sys.argv) > 2 else None
    main(topic, date)
