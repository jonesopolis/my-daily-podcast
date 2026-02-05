# My Daily Podcast

Generate personalized daily news podcasts with AI. Aggregates news from multiple sources, generates a two-host discussion script, and produces audio using text-to-speech.

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

You also need `ffmpeg` for audio processing:
```bash
brew install ffmpeg
```

### 2. Set up API keys

**Anthropic (for script generation):**
```bash
export ANTHROPIC_API_KEY="your-key-here"
```

**Google Cloud TTS (for audio):**
1. Create a Google Cloud project
2. Enable the Text-to-Speech API
3. Create a service account and download JSON credentials
4. Set the environment variable:
```bash
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/credentials.json"
```

### 3. Run it

```bash
python generate.py
```

Options:
- `python generate.py ai-dev-tools` - Generate for a specific topic
- `python generate.py --aggregate-only` - Just fetch news, no audio
- `python generate.py --script-only` - Generate script but skip audio

## Output

Generated files go to `output/YYYY-MM-DD/`:
- `*_raw.json` - Aggregated news data
- `*_script.txt` - Two-host podcast script
- `*_podcast.mp3` - Final audio file

## Adding Topics

1. Add a new entry to `config/interests.json`
2. Create a sources file in `sources/your-topic.json`
3. Run `python generate.py your-topic`

## Hosting (Optional)

To subscribe via podcast app, host the repo on GitHub Pages:

1. Update `base_url` in `config/settings.json` with your GitHub Pages URL
2. Push to GitHub with Pages enabled
3. Subscribe to `https://yourusername.github.io/my-daily-podcast/feed.xml`

## iOS Shortcut

Create a Shortcut that:
1. Triggers a GitHub Action (via webhook)
2. Or runs locally via SSH to your Mac
3. Then plays the latest episode from iCloud/Dropbox
