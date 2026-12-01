"""Build script for StoryClip AI — Windows EXE + Inno Setup installer.

Usage (run on Windows with venv activated):
    python build_windows.py          # build only
    python build_windows.py --clean  # wipe dist/build first
    python build_windows.py --installer  # build + compile installer (needs Inno Setup)

Requirements:
    pip install pyinstaller pillow
    FFmpeg must be on PATH or placed in assets/ffmpeg/
    Inno Setup 6 must be installed for --installer flag
"""
import sys
import subprocess
import shutil
from pathlib import Path

ROOT = Path(__file__).parent
DIST_DIR  = ROOT / "dist" / "StoryClipAI"
SPEC_FILE = ROOT / "storeclip_ai.spec"
ISS_FILE  = ROOT / "installer" / "setup.iss"
ISCC_PATHS = [
    r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    r"C:\Program Files\Inno Setup 6\ISCC.exe",
]


# ── helpers ──────────────────────────────────────────────────────────────────

def run(cmd, **kwargs):
    print(f"  $ {' '.join(str(c) for c in cmd)}")
    result = subprocess.run(cmd, **kwargs)
    if result.returncode != 0:
        print(f"  ERROR: command failed (exit {result.returncode})")
        sys.exit(result.returncode)


def clean():
    for d in ["dist", "build"]:
        p = ROOT / d
        if p.exists():
            shutil.rmtree(p)
            print(f"  Cleaned {d}/")


def ensure_icon():
    """Generate app.ico from scratch using Pillow if it doesn't exist or is empty."""
    ico_path = ROOT / "assets" / "icons" / "app.ico"
    ico_path.parent.mkdir(parents=True, exist_ok=True)
    if ico_path.exists() and ico_path.stat().st_size > 100:
        return  # already good

    try:
        from PIL import Image, ImageDraw, ImageFont
        sizes = [256, 128, 64, 48, 32, 16]
        imgs = []
        for sz in sizes:
            img = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            # Purple circle background
            draw.ellipse([0, 0, sz - 1, sz - 1], fill=(139, 53, 214, 255))
            # "S" glyph
            font_size = max(int(sz * 0.5), 8)
            try:
                font = ImageFont.truetype("arial.ttf", font_size)
            except Exception:
                font = ImageFont.load_default()
            bbox = draw.textbbox((0, 0), "S", font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            x = (sz - tw) // 2 - bbox[0]
            y = (sz - th) // 2 - bbox[1]
            draw.text((x, y), "S", fill=(255, 255, 255, 255), font=font)
            imgs.append(img)

        imgs[0].save(str(ico_path), format="ICO",
                     sizes=[(s, s) for s in sizes],
                     append_images=imgs[1:])
        print(f"  Created icon: {ico_path}")
    except ImportError:
        print("  Pillow not found — using placeholder icon (install Pillow for a real one)")
        # Write a minimal valid 1×1 ICO (40 bytes)
        ico_path.write_bytes(
            b'\x00\x00\x01\x00\x01\x00\x01\x01\x00\x00\x01\x00\x18\x00'
            b'\x28\x00\x00\x00\x16\x00\x00\x00\x28\x00\x00\x00\x01\x00'
            b'\x00\x00\x02\x00\x00\x00\x01\x00\x18\x00\x00\x00\x00\x00'
            b'\x03\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
            b'\x00\x00\x00\x00\x00\x00\x7f\x00\xff\x00\x00\x00\xff\xff'
        )


def bundle_ffmpeg():
    """Copy ffmpeg.exe / ffprobe.exe into dist if present in assets/ffmpeg/."""
    ffmpeg_src = ROOT / "assets" / "ffmpeg"
    if not ffmpeg_src.exists():
        print("  NOTE: assets/ffmpeg/ not found — FFmpeg must be on user's PATH")
        return
    ffmpeg_dst = DIST_DIR / "ffmpeg"
    ffmpeg_dst.mkdir(parents=True, exist_ok=True)
    for exe in ffmpeg_src.glob("*.exe"):
        shutil.copy2(exe, ffmpeg_dst / exe.name)
        print(f"  Bundled: {exe.name}")


# ── main steps ───────────────────────────────────────────────────────────────

def build_exe():
    print("\n[1/3] Checking requirements...")
    try:
        import PyInstaller
        print(f"  PyInstaller {PyInstaller.__version__}")
    except ImportError:
        print("  PyInstaller not installed. Run:  pip install pyinstaller")
        sys.exit(1)

    ensure_icon()

    print("\n[2/3] Running PyInstaller...")
    run([sys.executable, "-m", "PyInstaller", "--clean", "--noconfirm",
         str(SPEC_FILE)], cwd=ROOT)

    print("\n[3/3] Post-build steps...")
    bundle_ffmpeg()

    print(f"\n✅  EXE ready:  {DIST_DIR / 'StoryClipAI.exe'}")


def build_installer():
    iscc = None
    for path in ISCC_PATHS:
        if Path(path).exists():
            iscc = path
            break
    if not iscc:
        print("\n⚠️  Inno Setup (ISCC.exe) not found.")
        print("   Download from https://jrsoftware.org/isdl.php and install,")
        print(f"  then re-run:  python build_windows.py --installer")
        return

    print("\n[+] Compiling installer with Inno Setup...")
    run([iscc, str(ISS_FILE)], cwd=ROOT)
    out = ROOT / "dist" / "installer"
    print(f"✅  Installer: {list(out.glob('*.exe'))[0]}")


# ── entry point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    args = sys.argv[1:]

    if sys.platform != "win32":
        print("⚠️  This build script produces a Windows EXE.")
        print("   Run it on Windows (or via Wine/cross-compile) for a real build.")
        print("   Continuing anyway so you can inspect the output...\n")

    if "--clean" in args:
        clean()

    build_exe()

    if "--installer" in args:
        build_installer()

    print("\nDone.")
