"""Incremental comparison engine.

Compares two scan snapshots and produces a ranked list of directories
ordered by size growth, with software identification and smart aggregation.
Also classifies each entry as "active growth" (recently modified files) or
"likely residual" (stale data from deleted software).
"""

import os
import time

import config
from knowledge_base import identify

# How far back (seconds) we check file mtimes to classify "active" vs "residual"
RECENT_WINDOW_SECONDS = 600  # 10 minutes


def classify_growth(path: str) -> str:
    """Check whether files under *path* were recently modified.

    Returns ``"active"`` (recent writes found), ``"residual"`` (no recent
    writes — stale data), or ``"unknown"`` (path inaccessible).
    """
    now = time.time()
    try:
        with os.scandir(path) as it:
            for entry in it:
                try:
                    st = entry.stat(follow_symlinks=False)
                    if now - st.st_mtime < RECENT_WINDOW_SECONDS:
                        return "active"
                except OSError:
                    continue
    except (PermissionError, OSError):
        pass
    # One level deeper for a broader check
    try:
        for entry in os.scandir(path):
            if entry.is_dir(follow_symlinks=False):
                try:
                    with os.scandir(entry.path) as sub:
                        for sub_entry in sub:
                            try:
                                st = sub_entry.stat(follow_symlinks=False)
                                if now - st.st_mtime < RECENT_WINDOW_SECONDS:
                                    return "active"
                            except OSError:
                                continue
                except (PermissionError, OSError):
                    continue
    except (PermissionError, OSError):
        pass
    return "residual"


def compare_scans(prev_sizes: dict[str, dict], curr_sizes: dict[str, dict],
                  scan_root: str = "") -> list[dict]:
    """Return a list of {path, prev_size, curr_size, delta, software, category,
    severity, growth_state} sorted with actionable items first.
    """
    results: list[dict] = []

    for path, curr in curr_sizes.items():
        prev = prev_sizes.get(path, {})
        prev_size = prev.get("size", 0) if prev else 0
        curr_size = curr.get("size", 0)
        delta = curr_size - prev_size

        if abs(delta) < config.MIN_MEANINGFUL_DELTA_BYTES:
            continue

        software_name, category, severity = identify(path)

        results.append({
            "path": path,
            "prev_size": prev_size,
            "curr_size": curr_size,
            "delta": delta,
            "delta_pct": _pct(delta, prev_size),
            "software": software_name,
            "category": category,
            "severity": severity,
            "growth_state": classify_growth(path),
        })

    # Remove the scan root itself — never actionable
    results = [r for r in results if r["path"] != scan_root]

    # Phase 1: same-software chains — keep only the deepest (most specific) entry.
    # Example: Chrome, Chrome/Default, Chrome/Default/Cache → keep only Cache.
    results = _dedup_same_software_chain(results)

    # Phase 2: absorb non-actionable children into non-actionable parents.
    results = _aggregate_boring(results, scan_root)

    # Phase 3: remove generic parents whose growth is entirely explained by
    # software-identified children already visible in the list.
    results = _remove_explained_parents(results)

    # Sort: software-identified first, then by delta descending
    results.sort(key=lambda r: (0 if r["software"] else 1, -r["delta"]))

    return results[:config.TOP_N_RESULTS]


def _pct(delta: int, base: int) -> float:
    if base <= 0:
        return 100.0 if delta > 0 else 0.0
    return round(delta / base * 100, 1)


# ---------------------------------------------------------------------------
# Phase 1: same-software chain dedup
# ---------------------------------------------------------------------------

def _dedup_same_software_chain(results: list[dict]) -> list[dict]:
    """If a parent and its descendant share the same software name, keep only
    the deepest (most specific) one.  The parent's entry is removed and its
    delta is transferred to the child so the child shows the full growth
    that originated from it.
    """
    idx_map = {r["path"]: i for i, r in enumerate(results)}
    removed: set[int] = set()

    # Build ancestor chains: for each result, find all ancestors in results
    # that share the same software name.
    candidates = [(r["path"], i) for i, r in enumerate(results) if r["software"]]

    # Sort by depth descending (deepest first) so deep children absorb parents
    candidates.sort(key=lambda x: x[0].count(os.sep), reverse=True)

    for child_path, child_idx in candidates:
        if child_idx in removed:
            continue
        child_sw = results[child_idx]["software"]

        # Walk up ancestors until we hit the filesystem root.
        # Do NOT add the parent's delta — it represents the same physical
        # data as the child (each directory's size includes its subtree).
        parent_path = os.path.dirname(child_path)
        while True:
            pi = idx_map.get(parent_path)
            if pi is not None and pi not in removed and results[pi]["software"] == child_sw:
                # Same software — keep the deepest (most useful) path
                results[child_idx]["curr_size"] = max(
                    results[child_idx]["curr_size"], results[pi]["curr_size"])
                removed.add(pi)
            # Move up; stop when we can't go further
            next_up = os.path.dirname(parent_path)
            if next_up == parent_path:
                break
            parent_path = next_up

    return [r for i, r in enumerate(results) if i not in removed]


# ---------------------------------------------------------------------------
# Phase 2: aggregate boring children into boring parents
# ---------------------------------------------------------------------------

def _aggregate_boring(results: list[dict], scan_root: str) -> list[dict]:
    """Absorb children that have NO software identification into a parent that
    also has none, when the parent's growth explains most of the children's.

    Protected (kept visible):
      - Entries with software identification
      - High-severity entries
      - Entries whose parent is the scan root
    """
    by_parent: dict[str, list[int]] = {}
    idx_map: dict[str, int] = {r["path"]: i for i, r in enumerate(results)}

    for i, r in enumerate(results):
        parent = os.path.dirname(r["path"])
        if parent and parent in idx_map:
            by_parent.setdefault(parent, []).append(i)

    parent_paths = sorted(by_parent.keys(), key=lambda p: p.count(os.sep), reverse=True)
    absorbed: set[int] = set()

    for parent_path in parent_paths:
        if parent_path == scan_root:
            continue

        parent_idx = idx_map.get(parent_path)
        if parent_idx is None:
            continue

        # Parent is only eligible to absorb if it has NO software itself
        if results[parent_idx]["software"]:
            continue

        child_indices = by_parent.get(parent_path, [])
        eligible = [
            ci for ci in child_indices
            if ci not in absorbed
            and not results[ci]["software"]
            and results[ci]["severity"] != "high"
        ]
        if not eligible:
            continue

        parent_delta = results[parent_idx]["delta"]
        if parent_delta <= 0:
            continue

        eligible_delta = sum(results[ci]["delta"] for ci in eligible if results[ci]["delta"] > 0)
        if eligible_delta <= 0:
            continue

        if parent_delta >= eligible_delta * config.AGGREGATION_THRESHOLD:
            absorbed.update(eligible)

    return [r for i, r in enumerate(results) if i not in absorbed]


# ---------------------------------------------------------------------------
# Phase 3: remove generic parents explained by software children
# ---------------------------------------------------------------------------

def _remove_explained_parents(results: list[dict]) -> list[dict]:
    """Remove entries that have NO software match if their entire growth is
    explained by software-identified DESCENDANTS (not just direct children)
    that are already visible in the results list.

    Example: `/Users` (+1.3GB) has Chrome (+800MB) and WeChat (+500MB) as
    descendants → remove `/Users`, keep Chrome and WeChat.
    """
    removed: set[int] = set()
    idx_map: dict[str, int] = {r["path"]: i for i, r in enumerate(results)}

    for i, r in enumerate(results):
        if r["software"]:
            continue  # only target non-software entries

        parent_path = r["path"]
        parent_prefix = parent_path + os.sep
        parent_delta = r["delta"]
        if parent_delta <= 0:
            continue

        # Find all software-identified descendants in results
        explained = 0
        for j, other in enumerate(results):
            if i == j or j in removed:
                continue
            if not other["software"]:
                continue
            if other["path"] == parent_path or other["path"].startswith(parent_prefix):
                if other["delta"] > 0:
                    explained += other["delta"]

        if explained > 0 and explained >= parent_delta * 0.9:
            removed.add(i)

    return [r for i, r in enumerate(results) if i not in removed]
