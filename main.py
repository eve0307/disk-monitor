"""Entry point for the C-Drive Disk Monitor tool."""

import sys
import os

# Ensure the project root is on sys.path so imports work
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import ttkbootstrap as tb
import storage
import config
from gui import DiskMonitorApp


def main():
    # Initialize database
    storage.init_db()

    # Create themed window
    root = tb.Window(themename="litera", title=config.APP_NAME)

    # Set icon if available
    # root.iconbitmap(...)  # can add later

    app = DiskMonitorApp(root)

    root.mainloop()


if __name__ == "__main__":
    main()
