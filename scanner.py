"""Disk scanning engine — runs in a background thread.

On each scan:
  1. Walk the root directory tree using os.scandir.
  2. For directories whose mtime hasn't changed since the previous scan, reuse
     the cached size (avoid re-scanning unchanged subtrees).
  3. Store per-directory (path, size, file_count, mtime) in SQLite via storage.
"""

import os
import time
import threading

import config
import storage


class ScanCancelled(Exception):
    """Raised inside the scanner thread when cancellation is requested."""


class Scanner:
    def __init__(self):
        self._cancel_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._running = False
        self._progress = 0.0          # 0.0 - 1.0
        self._current_path = ""
        self._scan_count = 0
        self._last_scan_id: int | None = None
        # (mtimestamp caching removed — directory mtimes don't propagate upward)

        # Callbacks (set by GUI)
        self.on_progress: callable | None = None      # (progress: float, path: str)
        self.on_scan_complete: callable | None = None  # (scan_id: int)
        self.on_error: callable | None = None           # (message: str)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def start(self, root_path: str, interval_seconds: int = 300):
        """Begin periodic scanning in a background thread."""
        if self._running:
            return
        self._cancel_event.clear()
        self._running = True
        self._thread = threading.Thread(
            target=self._scan_loop,
            args=(root_path, interval_seconds),
            daemon=True,
        )
        self._thread.start()

    def stop(self):
        """Request stop and wait for the thread to finish."""
        self._running = False
        self._cancel_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=2.0)

    def is_running(self) -> bool:
        return self._running

    @property
    def last_scan_id(self) -> int | None:
        return self._last_scan_id

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------
    def _scan_loop(self, root_path: str, interval_seconds: int):
        """Main loop: scan, sleep, repeat until stopped."""
        while self._running and not self._cancel_event.is_set():
            scan_start = time.time()
            try:
                self._run_single_scan(root_path)
            except ScanCancelled:
                break
            except PermissionError:
                if self.on_error:
                    self.on_error("权限不足：请以管理员身份运行本程序。")
                break
            except Exception as exc:
                if self.on_error:
                    self.on_error(f"扫描出错: {exc}")
                # Continue despite errors

            # Wait for the next interval (subtract scan duration)
            elapsed = time.time() - scan_start
            wait_seconds = max(0, interval_seconds - elapsed)
            if self._cancel_event.wait(wait_seconds):
                break

        self._running = False

    def _run_single_scan(self, root_path: str):
        """Perform one full scan of root_path."""
        if self._cancel_event.is_set():
            raise ScanCancelled()

        prev_scan = storage.get_latest_scan(root_path)
        is_baseline = prev_scan is None

        scan_id = storage.create_scan(
            root_path,
            scan_type="baseline" if is_baseline else "incremental",
        )

        entries: list[tuple[str, int, int, float]] = []

        # Count total directories for progress estimation
        self._current_path = "正在统计目录数量..."
        total_dirs = self._count_dirs(root_path)
        scanned_dirs = 0

        for dirpath, size, file_count, mtime in self._walk(root_path):
            if self._cancel_event.is_set():
                raise ScanCancelled()

            scanned_dirs += 1
            self._current_path = dirpath
            if total_dirs > 0:
                self._progress = min(0.99, scanned_dirs / total_dirs)
                if self.on_progress:
                    self.on_progress(self._progress, dirpath)

            entries.append((dirpath, size, file_count, mtime))

        # Save
        storage.save_directory_sizes(scan_id, entries)

        # Update total size
        total_size = sum(e[1] for e in entries)
        with storage.get_connection() as conn:
            # Recompute total from entries to include skipped content dirs properly
            conn.execute(
                "UPDATE scans SET total_size = ? WHERE id = ?",
                (total_size, scan_id),
            )

        # Prune old data
        storage.delete_old_scans(root_path, keep_count=200)

        self._last_scan_id = scan_id
        self._scan_count += 1
        self._progress = 1.0

        if self.on_scan_complete:
            self.on_scan_complete(scan_id)

    def _count_dirs(self, root: str) -> int:
        """Rough count of directories under root for progress estimation."""
        count = 0
        try:
            for dirpath, dirnames, _filenames in os.walk(root):
                dirnames[:] = [d for d in dirnames if self._should_enter(os.path.join(dirpath, d))]
                count += 1
                if count > 50000:  # Cap to avoid slowdown
                    return count
        except (PermissionError, OSError):
            pass
        return max(count, 1)

    def _walk(self, root: str):
        """Walk directory tree, yielding (path, size_bytes, file_count, mtime).

        Uses os.scandir for fast iteration.  Does NOT use mtime caching because
        directory mtime does not propagate upward on any filesystem — a changed
        grandchild does not update the grandparent's mtime, so subtree-level
        cache-hit checks are unsafe.
        """
        total_size = 0
        total_files = 0

        try:
            with os.scandir(root) as dir_entries:
                for entry in dir_entries:
                    if self._cancel_event.is_set():
                        raise ScanCancelled()
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            if not self._should_enter(entry.path):
                                total_size += entry.stat(follow_symlinks=False).st_size
                                continue
                            # Recurse; only the LAST yielded entry is the direct
                            # child's own total — earlier ones are descendants.
                            last_sub_size = 0
                            last_sub_files = 0
                            for subpath, sub_size, sub_files, _sub_mtime in self._walk(entry.path):
                                last_sub_size = sub_size
                                last_sub_files = sub_files
                                yield (subpath, sub_size, sub_files, _sub_mtime)
                            total_size += last_sub_size
                            total_files += last_sub_files
                        elif entry.is_file(follow_symlinks=False):
                            total_size += entry.stat(follow_symlinks=False).st_size
                            total_files += 1
                    except OSError:
                        pass
        except (PermissionError, OSError):
            pass

        try:
            current_mtime = os.stat(root).st_mtime
        except OSError:
            current_mtime = 0.0
        yield (root, total_size, total_files, current_mtime)

    def _should_enter(self, path: str) -> bool:
        """Return False for directories we should skip entirely."""
        basename = os.path.basename(path)

        if basename in config.SKIP_DIRS:
            return False
        if path.startswith(config.SKIP_PREFIXES):
            return False
        # On Windows, skip junction points and symlinks
        if os.path.islink(path):
            return False

        return True
