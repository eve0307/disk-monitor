"""Configuration constants with platform detection."""

import os
import sys
import platform

IS_WINDOWS = platform.system() == "Windows"
IS_MAC = platform.system() == "Darwin"

# ---------- scan target ----------
# On Windows: monitor the entire C: drive
# On Mac (for testing): monitor user home by default, can be changed
if IS_WINDOWS:
    DEFAULT_SCAN_ROOT = "C:\\"
    DEFAULT_DATA_DIR = "D:\\DiskMonitor"
    FALLBACK_DATA_DIR = os.path.join(os.environ.get("USERPROFILE", "C:\\"), "DiskMonitor")
    KNOWN_DRIVES = ["C:\\", "D:\\", "E:\\", "F:\\", "G:\\"]
else:
    DEFAULT_SCAN_ROOT = os.path.expanduser("~")
    DEFAULT_DATA_DIR = os.path.join(os.path.expanduser("~"), "DiskMonitorData")
    FALLBACK_DATA_DIR = os.path.join(os.path.expanduser("~"), "DiskMonitorData")
    KNOWN_DRIVES = ["/"]

DEFAULT_SCAN_INTERVAL_SECONDS = 300   # 5 minutes
MIN_SCAN_INTERVAL_SECONDS = 60        # 1 minute minimum
MAX_SCAN_INTERVAL_SECONDS = 3600      # 1 hour maximum

# ---------- scanning ----------
# Skip these exact directory names during scanning (platform-specific)
if IS_WINDOWS:
    SKIP_DIRS = {
        "$Recycle.Bin", "System Volume Information", "MSOCache",
        "Recovery", "Boot", "swapfile.sys", "pagefile.sys",
    }
else:
    SKIP_DIRS = {
        ".Trash", ".fseventsd", ".Spotlight-V100",
    }

SKIP_PREFIXES = ("\\\\?\\",)  # UNC prefix artefacts

# Directories whose contents are skipped (but size is recorded from os.stat)
SKIP_CONTENT_DIRS = set()

# Minimum size change in bytes to consider "meaningful" (10 MB)
MIN_MEANINGFUL_DELTA_BYTES = 10 * 1024 * 1024

# ---------- display ----------
TOP_N_RESULTS = 30
APP_NAME = "C盘空间监控诊断工具"
WINDOW_SIZE = (1280, 800)

# ---------- aggregation ----------
# If a parent dir accounts for >= this fraction of children's total growth, show parent
AGGREGATION_THRESHOLD = 0.80
