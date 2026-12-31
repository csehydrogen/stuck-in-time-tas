"""Paths shared by the simulator and recorder. Use absolute directories."""
import os
from pathlib import Path

STEAM_DIR = Path(os.environ.get("SIT_STEAM_DIR", r"C:\Program Files (x86)\Steam"))
GAME_DIR = Path(os.environ.get("SIT_GAME_DIR", STEAM_DIR / "steamapps/common/Loop Odyssey"))
if not STEAM_DIR.is_absolute() or not GAME_DIR.is_absolute():
    raise ValueError("SIT_STEAM_DIR and SIT_GAME_DIR require absolute paths")
STEAM = STEAM_DIR / "steam.exe"
GAME = GAME_DIR / "LoopOdyssey.exe"
