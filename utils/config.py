"""Application configuration and constants."""
import os
from pathlib import Path

APP_NAME = "StoryClip AI"
APP_VERSION = "1.0.0"
APP_AUTHOR = "StoryClip"

# Directories
BASE_DIR = Path(__file__).parent.parent
ASSETS_DIR = BASE_DIR / "assets"
STYLES_DIR = ASSETS_DIR / "styles"
ICONS_DIR = ASSETS_DIR / "icons"

# User data directory
USER_DATA_DIR = Path.home() / ".storyclip_ai"
PROJECTS_DIR = USER_DATA_DIR / "projects"
TEMP_DIR = USER_DATA_DIR / "temp"
LOGS_DIR = USER_DATA_DIR / "logs"
DB_PATH = USER_DATA_DIR / "storyclip.db"

for d in [USER_DATA_DIR, PROJECTS_DIR, TEMP_DIR, LOGS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Video settings
SUPPORTED_FORMATS = {".mp4", ".mov", ".mkv", ".avi", ".webm"}
MAX_VIDEO_DURATION = 3600  # 60 minutes

# Output settings
OUTPUT_WIDTH = 1080
OUTPUT_HEIGHT = 1920
OUTPUT_FPS = 30
OUTPUT_VIDEO_CODEC = "libx264"
OUTPUT_AUDIO_CODEC = "aac"

# Clip settings
MIN_CLIP_DURATION = 15
MAX_CLIP_DURATION = 90
DEFAULT_PADDING_SECONDS = 2.0

# Whisper settings
WHISPER_MODEL = "base"
WHISPER_LANGUAGE = "en"

# AI settings
MAX_TRANSCRIPT_CHUNK = 4000  # characters per AI chunk
CHUNK_OVERLAP = 500

# Keyring service name
KEYRING_SERVICE = "storyclip_ai"
