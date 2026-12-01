# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for StoryClip AI — Windows one-folder build."""

import sys
from pathlib import Path

ROOT = Path(SPECPATH)

block_cipher = None

a = Analysis(
    [str(ROOT / 'main.py')],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[
        (str(ROOT / 'assets'), 'assets'),
    ],
    hiddenimports=[
        # PySide6
        'PySide6.QtCore',
        'PySide6.QtGui',
        'PySide6.QtWidgets',
        'PySide6.QtMultimedia',
        'PySide6.QtMultimediaWidgets',
        # SQLAlchemy dialects
        'sqlalchemy.dialects.sqlite',
        # keyring backends
        'keyring.backends.Windows',
        'keyrings.alt.file',
        'keyrings.alt.Gnome',
        # faster-whisper / ctranslate2
        'ctranslate2',
        'faster_whisper',
        # yt-dlp
        'yt_dlp',
        'yt_dlp.extractor',
        'yt_dlp.postprocessor',
        # anthropic
        'anthropic',
        'httpx',
        # pydantic
        'pydantic',
        'pydantic.v1',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter',
        'matplotlib',
        'numpy.distutils',
        'IPython',
        'jupyter',
        'notebook',
        'pytest',
        'sphinx',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# Remove duplicate Qt DLLs that PyInstaller sometimes double-bundles
seen = set()
unique_binaries = []
for b in a.binaries:
    name = b[0].lower()
    if name not in seen:
        seen.add(name)
        unique_binaries.append(b)
a.binaries = unique_binaries

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='StoryClipAI',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,                   # no console window
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / 'assets' / 'icons' / 'app.ico'),
    version=str(ROOT / 'version_info.txt'),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='StoryClipAI',
)
