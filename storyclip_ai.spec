# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec file for StoryClip AI Windows build."""

import sys
from pathlib import Path

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[
        # Include FFmpeg if bundling - otherwise it must be in PATH
        # ('path/to/ffmpeg.exe', '.'),
        # ('path/to/ffprobe.exe', '.'),
    ],
    datas=[
        ('assets', 'assets'),
    ],
    hiddenimports=[
        'PySide6.QtWidgets',
        'PySide6.QtCore',
        'PySide6.QtGui',
        'PySide6.QtMultimedia',
        'sqlalchemy.dialects.sqlite',
        'faster_whisper',
        'anthropic',
        'google.generativeai',
        'keyring.backends.Windows',
        'keyrings.alt.file',
        'ctranslate2',
        'tokenizers',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib', 'jupyter'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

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
    console=False,  # No console window
    icon='assets/icons/app.ico',
    version='version_info.txt',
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
