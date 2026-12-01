# StoryClip AI

**StoryClip AI** is a Windows desktop application that analyzes long AI-generated story videos (20–60 minutes), identifies the most suspenseful and engaging moments, automatically cuts them into clips, and exports them as TikTok-ready 9:16 MP4 files.

---

## Features

- **YouTube Import** — paste any YouTube URL; fetches metadata + thumbnail preview, downloads via yt-dlp, then flows straight into analysis
- **AI-powered story analysis** — Claude or Gemini understands the full narrative before selecting clips
- **Faster-Whisper transcription** — accurate English transcription with timestamps (runs locally, no API cost)
- **Suspense scoring** — 6-dimension scoring: suspense, emotional, shock, curiosity, context, TikTok potential
- **Automatic clip selection** — 5–15 clips, configurable duration and selection style
- **TikTok formatting** — 1080×1920 9:16, three layout options (blur background, smart crop, fullscreen)
- **Synchronized subtitles** — 4 subtitle styles burned into output
- **Non-destructive** — original video is never modified
- **Full export** — individual MP4s or ZIP archive

---

## Requirements

### System
- Windows 10/11 (64-bit) or Linux
- Python 3.11+
- **FFmpeg** in PATH ([download](https://ffmpeg.org/download.html))
- 4 GB RAM minimum (8 GB recommended for large videos)
- An Anthropic Claude API key **or** Google Gemini API key

### Python dependencies
See `requirements.txt` — key packages: `PySide6`, `yt-dlp`, `faster-whisper`, `anthropic`, `sqlalchemy`.

---

## Installation

### From source

```bash
git clone https://github.com/storyclipai/storyclip_ai
cd storyclip_ai
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate    # Linux/Mac
pip install -r requirements.txt
python main.py
```

### Windows EXE (after building)

Run the installer: `StoryClipAI_Setup_v1.0.0.exe`

---

## Configuration

### FFmpeg

Download FFmpeg from https://ffmpeg.org and add the `bin/` folder to your `PATH`.

Verify: `ffmpeg -version`

### API Keys

1. Launch StoryClip AI
2. Go to **AI Settings** in the sidebar
3. Enter your Anthropic Claude or Google Gemini API key
4. Click **Test Connection** then **Save Settings**

Keys are stored securely using Windows Credential Manager (or `keyrings.alt` on Linux).

#### Getting an Anthropic API key
- Sign up at https://console.anthropic.com
- Create an API key under "API Keys"
- Note: AI analysis incurs API charges (~$0.01–0.10 per video depending on length)

#### Getting a Google Gemini API key
- Visit https://aistudio.google.com/app/apikey

---

## Usage

1. Click **New Project** in the sidebar
2. Drop or browse to your video file (MP4, MOV, MKV, AVI, WEBM)
3. Set a project name and click **Create Project & Start Analysis**
4. Configure analysis settings (Whisper model, number of clips, style)
5. Click **Start Analysis** — transcription and AI analysis run in the background
6. Review clips in the **Clip Library**
7. Click **Render All Clips** to generate TikTok-formatted MP4s
8. Export via **Export as ZIP** or **Export All Clips**

---

## Building the Windows EXE

```bash
pip install pyinstaller
pyinstaller storyclip_ai.spec
```

Output is in `dist/StoryClipAI/`. To create an installer, open `installer/setup.iss` in [Inno Setup](https://jrsoftware.org/isinfo.php).

---

## Project Structure

```
storyclip_ai/
├── main.py                # Entry point
├── app/                   # Main window and navigation
├── ui/                    # Page widgets
│   └── components/        # Reusable widgets
├── core/                  # Video, audio, transcription, rendering
├── ai/                    # AI providers (Anthropic, Gemini) and schemas
├── database/              # SQLAlchemy models and repositories
├── workers/               # QThread background workers
├── utils/                 # Config, logging, FFmpeg, validation
├── assets/                # Styles and icons
├── tests/                 # Unit tests
└── installer/             # Inno Setup script
```

---

## Running Tests

```bash
python tests/test_transcription.py
python tests/test_ai_analysis.py
python tests/test_clip_selection.py
python tests/test_video_rendering.py
```

---

## License

MIT License — see LICENSE file.
