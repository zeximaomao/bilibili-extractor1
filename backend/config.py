import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DOWNLOAD_ROOT = BASE_DIR / "downloads"
TEMP_ROOT = BASE_DIR / "temp"
CLEANUP_AFTER_SECONDS = 1800  # 30 分钟清理空闲任务


def ensure_dirs():
    DOWNLOAD_ROOT.mkdir(exist_ok=True)
    TEMP_ROOT.mkdir(exist_ok=True)
