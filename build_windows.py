"""Build script for Windows EXE using PyInstaller.

Usage (run on Windows with venv activated):
    python build_windows.py

Output:
    dist/StoryClipAI/StoryClipAI.exe  — standalone folder
    dist/installer/                    — after running Inno Setup
"""
import sys
import subprocess
import shutil
from pathlib import Path

ROOT = Path(__file__).parent


def check_requirements():
    missing = []
    try:
        import PyInstaller
    except ImportError:
        missing.append("pyinstaller")
    if missing:
        print(f"Missing: {missing}. Run: pip install {' '.join(missing)}")
        sys.exit(1)


def clean():
    for d in ["dist", "build"]:
        p = ROOT / d
        if p.exists():
            shutil.rmtree(p)
            print(f"Cleaned {d}/")


def create_placeholder_icon():
    """Create a minimal ICO if none exists."""
    icon_dir = ROOT / "assets" / "icons"
    icon_dir.mkdir(parents=True, exist_ok=True)
    ico_path = icon_dir / "app.ico"
    if not ico_path.exists():
        # Create a minimal valid 16x16 ICO via PIL if available
        try:
            from PIL import Image, ImageDraw
            img = Image.new("RGBA", (256, 256), (123, 47, 190, 255))
            draw = ImageDraw.Draw(img)
            draw.text((80, 100), "SC", fill=(255, 255, 255, 255))
            img.save(str(ico_path), format="ICO", sizes=[(256, 256), (64, 64), (32, 32), (16, 16)])
            print(f"Created icon: {ico_path}")
        except ImportError:
            # Create empty placeholder
            ico_path.write_bytes(b"")
            print(f"Placeholder icon created (install Pillow for a real icon)")


def build():
    print("Building StoryClip AI for Windows...")
    check_requirements()
    create_placeholder_icon()

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--clean",
        "--noconfirm",
        "storyclip_ai.spec",
    ]
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode != 0:
        print("PyInstaller failed!")
        sys.exit(1)

    print("\n✅ Build complete!")
    print(f"   EXE: dist/StoryClipAI/StoryClipAI.exe")
    print("\nTo create installer:")
    print("   1. Install Inno Setup: https://jrsoftware.org/isinfo.php")
    print("   2. Open installer/setup.iss in Inno Setup IDE")
    print("   3. Click Compile")


if __name__ == "__main__":
    if "--clean" in sys.argv:
        clean()
    build()
