"""Main GUI for the disk monitor tool.

Layout:
  ┌─────────────────────────────────────────────────────┐
  │  Status bar: free space | scan count | last scan   │
  ├──────────────────────┬──────────────────────────────┤
  │  Growth ranking list │  Chart (free space + path)   │
  │  (Treeview)          │  (matplotlib)                │
  ├──────────────────────┴──────────────────────────────┤
  │  [Start] [Stop] interval:[dropdown] [Settings]     │
  └─────────────────────────────────────────────────────┘
"""

import os
import shutil
import sys
import time
import threading
import tkinter as tk
from tkinter import ttk, messagebox

import ttkbootstrap as tb
from ttkbootstrap.constants import *
import matplotlib
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import matplotlib.ticker as mticker

import config
import storage
from scanner import Scanner
from comparator import compare_scans
from notifier import send_notification

# ---------------------------------------------------------------------------
# CJK font setup for matplotlib (platform-specific)
# ---------------------------------------------------------------------------

def _setup_matplotlib_cjk_font():
    """Configure matplotlib to use a CJK-capable font so chart labels render."""
    if sys.platform == "darwin":
        # macOS — try common CJK fonts
        for font_name in ("Heiti SC", "PingFang SC", "STHeiti", "Arial Unicode MS"):
            try:
                matplotlib.font_manager.findfont(font_name, fallback_to_default=False)
                matplotlib.rcParams["font.sans-serif"] = [font_name, "DejaVu Sans"]
                return
            except Exception:
                continue
    elif sys.platform == "win32":
        for font_name in ("Microsoft YaHei", "SimHei", "SimSun"):
            try:
                matplotlib.font_manager.findfont(font_name, fallback_to_default=False)
                matplotlib.rcParams["font.sans-serif"] = [font_name, "DejaVu Sans"]
                return
            except Exception:
                continue

    # Fallback: suppress glyph warnings
    matplotlib.rcParams["font.sans-serif"] = ["DejaVu Sans"]

_setup_matplotlib_cjk_font()


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _fmt_size(size_bytes: int) -> str:
    """Human-readable size string."""
    if size_bytes < 0:
        return f"-{_fmt_size(-size_bytes)}"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(size_bytes) < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} PB"


def _fmt_time(ts: float) -> str:
    """Timestamp → HH:MM:SS."""
    return time.strftime("%H:%M:%S", time.localtime(ts))


def _free_space(path: str) -> int:
    """Return free space in bytes for the drive containing `path`."""
    try:
        return shutil.disk_usage(path).free
    except Exception:
        return 0


# ---------------------------------------------------------------------------
# Settings dialog
# ---------------------------------------------------------------------------

class SettingsDialog(tk.Toplevel):
    def __init__(self, parent, current_interval: int, scan_root: str):
        super().__init__(parent)
        self.title("设置")
        self.geometry("520x320")
        self.resizable(True, True)
        self.minsize(460, 280)
        self.transient(parent)
        self.grab_set()

        self.result: dict | None = None

        frame = ttk.Frame(self, padding=20)
        frame.pack(fill=BOTH, expand=True)
        frame.columnconfigure(0, weight=0)
        frame.columnconfigure(1, weight=1)

        # Row 0: scan interval
        ttk.Label(frame, text="扫描间隔:").grid(row=0, column=0, sticky=W, pady=(0, 6))
        row0 = ttk.Frame(frame)
        row0.grid(row=0, column=1, sticky=EW, padx=(10, 0), pady=(0, 6))
        self.interval_var = tk.IntVar(value=current_interval)
        ttk.Spinbox(row0, from_=60, to=3600, increment=60,
                    textvariable=self.interval_var, width=6).pack(side=LEFT)
        ttk.Label(row0, text="秒  (60-3600，默认300=5分钟)").pack(side=LEFT, padx=(6, 0))

        # Row 1: scan root
        ttk.Label(frame, text="扫描根目录:").grid(row=1, column=0, sticky=W, pady=(10, 6))
        self.root_var = tk.StringVar(value=scan_root)
        ttk.Entry(frame, textvariable=self.root_var).grid(
            row=1, column=1, sticky=EW, padx=(10, 0), pady=(10, 6))

        # Row 2: min delta
        ttk.Label(frame, text="最小变化阈值:").grid(row=2, column=0, sticky=W, pady=(10, 6))
        row2 = ttk.Frame(frame)
        row2.grid(row=2, column=1, sticky=EW, padx=(10, 0), pady=(10, 6))
        self.delta_var = tk.IntVar(value=config.MIN_MEANINGFUL_DELTA_BYTES // (1024 * 1024))
        ttk.Spinbox(row2, from_=1, to=1000, increment=5,
                    textvariable=self.delta_var, width=6).pack(side=LEFT)
        ttk.Label(row2, text="MB  (低于此值的变化不显示)").pack(side=LEFT, padx=(6, 0))

        # Row 3: data directory
        ttk.Label(frame, text="数据存储位置:").grid(row=3, column=0, sticky=W, pady=(15, 10))
        ttk.Label(frame, text=storage.get_data_dir(), font=("", 8), foreground="#666").grid(
            row=3, column=1, sticky=W, padx=(10, 0), pady=(15, 10))

        # Row 4: warning for Windows
        if config.IS_WINDOWS:
            ttk.Label(
                frame,
                text="注意: 建议以管理员身份运行，否则无法扫描系统目录。",
                font=("", 8), foreground="#dc3545",
            ).grid(row=4, column=0, columnspan=2, sticky=W, pady=(0, 10))

        # Buttons
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=5, column=0, columnspan=2, sticky=E, pady=(10, 0))
        ttk.Button(btn_frame, text="取消", command=self.destroy, style="secondary.TButton").pack(
            side=RIGHT, padx=(5, 0))
        ttk.Button(btn_frame, text="保存", command=self._save).pack(side=RIGHT)

    def _save(self):
        self.result = {
            "interval": self.interval_var.get(),
            "scan_root": self.root_var.get(),
            "min_delta_bytes": self.delta_var.get() * 1024 * 1024,
        }
        self.destroy()


# ---------------------------------------------------------------------------
# main app
# ---------------------------------------------------------------------------

class DiskMonitorApp:
    def __init__(self, root: tb.Window):
        self.root = root
        self.root.title(config.APP_NAME)
        self.root.geometry(f"{config.WINDOW_SIZE[0]}x{config.WINDOW_SIZE[1]}")
        self.root.minsize(1024, 640)

        # State
        self.scanner = Scanner()
        self.scan_root = config.DEFAULT_SCAN_ROOT
        self.scan_interval = config.DEFAULT_SCAN_INTERVAL_SECONDS
        self.monitoring = False
        self.selected_path: str | None = None
        self._last_notified_software: dict[str, float] = {}  # path -> last notify time
        self._gui_update_scheduled = False

        # Wire scanner callbacks
        self.scanner.on_progress = self._on_progress
        self.scanner.on_scan_complete = self._on_scan_complete
        self.scanner.on_error = self._on_error

        self._build_ui()
        self._update_free_space_display()
        self._update_chart()

    # ==================================================================
    # Build UI
    # ==================================================================

    def _build_ui(self):
        # -- Top status bar --
        status_frame = ttk.Frame(self.root, padding=(10, 8))
        status_frame.pack(fill=X)

        self.lbl_free = ttk.Label(status_frame, font=("", 13, "bold"))
        self.lbl_free.pack(side=LEFT, padx=(0, 30))

        self.lbl_scan_count = ttk.Label(status_frame, text="扫描次数: 0")
        self.lbl_scan_count.pack(side=LEFT, padx=(0, 20))

        self.lbl_last_scan = ttk.Label(status_frame, text="上次扫描: —")
        self.lbl_last_scan.pack(side=LEFT, padx=(0, 20))

        self.lbl_status = ttk.Label(
            status_frame, text="● 已停止",
            bootstyle="secondary",
        )
        self.lbl_status.pack(side=LEFT, padx=(0, 20))

        self.lbl_progress = ttk.Label(status_frame, text="", bootstyle="info")
        self.lbl_progress.pack(side=LEFT, padx=(10, 0))

        # -- Middle: PanedWindow (list | chart) --
        paned = ttk.PanedWindow(self.root, orient=HORIZONTAL)
        paned.pack(fill=BOTH, expand=True, padx=10, pady=(0, 5))

        left = ttk.Frame(paned, padding=(0, 0))
        right = ttk.Frame(paned, padding=(0, 0))
        paned.add(left, weight=45)
        paned.add(right, weight=55)

        self._build_list_panel(left)
        self._build_chart_panel(right)

        # -- Bottom controls --
        ctrl_frame = ttk.Frame(self.root, padding=(10, 8))
        ctrl_frame.pack(fill=X)

        self.btn_start = ttk.Button(
            ctrl_frame, text="▶  开始监控", bootstyle="success",
            command=self.start_monitoring,
        )
        self.btn_start.pack(side=LEFT, padx=(0, 8))

        self.btn_stop = ttk.Button(
            ctrl_frame, text="⏹  停止", bootstyle="danger",
            command=self.stop_monitoring, state=DISABLED,
        )
        self.btn_stop.pack(side=LEFT, padx=(0, 20))

        ttk.Label(ctrl_frame, text="扫描间隔:").pack(side=LEFT)
        self.interval_var = tk.IntVar(value=self.scan_interval // 60)
        self.cmb_interval = ttk.Combobox(
            ctrl_frame, textvariable=self.interval_var, width=8,
            values=["1 分钟", "3 分钟", "5 分钟", "10 分钟", "20 分钟", "30 分钟", "60 分钟"],
            state="readonly",
        )
        self.cmb_interval.current(2)  # default: 5 min
        self.cmb_interval.pack(side=LEFT, padx=(5, 15))
        self.cmb_interval.bind("<<ComboboxSelected>>", self._on_interval_changed)

        self.btn_settings = ttk.Button(
            ctrl_frame, text="⚙  设置", bootstyle="secondary",
            command=self._open_settings,
        )
        self.btn_settings.pack(side=RIGHT, padx=(5, 0))

        self.btn_export = ttk.Button(
            ctrl_frame, text="📋  导出报告", bootstyle="info-outline",
            command=self._export_report,
        )
        self.btn_export.pack(side=RIGHT, padx=(5, 0))

        # -- Close handler --
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_list_panel(self, parent: ttk.Frame):
        header = ttk.Frame(parent)
        header.pack(fill=X, pady=(5, 5))
        ttk.Label(header, text="增长目录排行", font=("", 12, "bold")).pack(side=LEFT)

        # Treeview columns: path, delta, size, software, growth_state, severity
        columns = ("delta", "size", "software", "growth_state", "severity")
        self.tree = ttk.Treeview(
            parent, columns=columns, show="tree headings",
            selectmode="browse",
        )
        self.tree.heading("#0", text="目录路径")
        self.tree.heading("delta", text="增量")
        self.tree.heading("size", text="当前大小")
        self.tree.heading("software", text="关联软件")
        self.tree.heading("growth_state", text="状态")
        self.tree.heading("severity", text="预警")

        self.tree.column("#0", width=220, stretch=True)
        self.tree.column("delta", width=90, anchor=E)
        self.tree.column("size", width=90, anchor=E)
        self.tree.column("software", width=120, anchor=CENTER)
        self.tree.column("growth_state", width=90, anchor=CENTER)
        self.tree.column("severity", width=60, anchor=CENTER)

        # Scrollbar
        scrollbar = ttk.Scrollbar(parent, orient=VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar.pack(side=RIGHT, fill=Y)

        # Selection → update chart for selected path
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)

        # Tag styles for severity
        self.tree.tag_configure("high", foreground="#dc3545")
        self.tree.tag_configure("medium", foreground="#fd7e14")
        self.tree.tag_configure("low", foreground="#6c757d")
        self.tree.tag_configure("dimmed", foreground="#888888")

    def _build_chart_panel(self, parent: ttk.Frame):
        header = ttk.Frame(parent)
        header.pack(fill=X, pady=(5, 5))
        self.lbl_chart_title = ttk.Label(
            header, text="C盘剩余空间趋势", font=("", 12, "bold"))
        self.lbl_chart_title.pack(side=LEFT)

        self.fig = Figure(figsize=(5, 3.5), dpi=100, facecolor="#f8f9fa")
        self.fig.subplots_adjust(left=0.12, right=0.95, top=0.92, bottom=0.18)

        self.ax1 = self.fig.add_subplot(111)
        self.ax1.set_facecolor("#f8f9fa")
        self.line_free, = self.ax1.plot([], [], "b-o", markersize=4, linewidth=2, label="C盘剩余空间")
        self.line_path, = self.ax1.plot([], [], "r--s", markersize=4, linewidth=1.5, label="选中目录大小")
        self.ax1.legend(loc="upper right", fontsize=8)
        self.ax1.grid(True, alpha=0.3)
        self.ax1.set_xlabel("扫描次数", fontsize=8)
        self.ax1.set_ylabel("大小", fontsize=8)

        # Twin axis for path size on right
        self.ax2 = self.ax1.twinx()
        self.ax2.set_ylabel("目录大小", fontsize=8)
        self.ax2.set_visible(False)  # hidden until a path is selected

        canvas = FigureCanvasTkAgg(self.fig, master=parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=BOTH, expand=True)

        # Optional toolbar
        toolbar = NavigationToolbar2Tk(canvas, parent, pack_toolbar=False)
        toolbar.update()
        toolbar.pack(fill=X)

        self._canvas = canvas

    # ==================================================================
    # Scanner callbacks (called from bg thread — schedule on main thread)
    # ==================================================================

    def _on_progress(self, progress: float, current_path: str):
        self.root.after(0, self._update_progress, progress, current_path)

    def _update_progress(self, progress: float, current_path: str):
        if progress < 1.0:
            pct = int(progress * 100)
            short = current_path
            if len(short) > 60:
                short = "…" + short[-59:]
            self.lbl_progress.config(text=f"扫描中 {pct}% — {short}")

    def _on_scan_complete(self, scan_id: int):
        self.root.after(0, self._handle_scan_complete, scan_id)

    def _handle_scan_complete(self, scan_id: int):
        self.lbl_progress.config(text="")
        self._update_free_space_display()
        self._refresh_list()
        self._update_chart()
        self._schedule_next_gui_update()

        # Check for high-severity growth and notify
        self._check_and_notify()

    def _on_error(self, msg: str):
        self.root.after(0, self._handle_error, msg)

    def _handle_error(self, msg: str):
        self.lbl_status.config(text="⚠ 错误", bootstyle="danger")
        messagebox.showerror("扫描错误", msg)

    # ==================================================================
    # Actions
    # ==================================================================

    def start_monitoring(self):
        self.scan_interval = self._parse_interval()
        self.scanner.start(self.scan_root, self.scan_interval)
        self.monitoring = True
        self.btn_start.config(state=DISABLED)
        self.btn_stop.config(state=NORMAL)
        self.lbl_status.config(text="● 监控中", bootstyle="success")
        self.cmb_interval.config(state=DISABLED)

    def stop_monitoring(self):
        self.scanner.stop()
        self.monitoring = False
        self.btn_start.config(state=NORMAL)
        self.btn_stop.config(state=DISABLED)
        self.lbl_status.config(text="● 已停止", bootstyle="secondary")
        self.lbl_progress.config(text="")
        self.cmb_interval.config(state="readonly")

    def _refresh_list(self):
        """Re-compute the top-N growth list and update the treeview."""
        # Need at least 2 scans
        scans = storage.get_scan_timeseries(self.scan_root, limit=200)
        if len(scans) < 2:
            for item in self.tree.get_children():
                self.tree.delete(item)
            self.tree.insert("", END, text="需要至少完成2次扫描才能对比", values=("", "", "", "", ""))
            return

        prev = storage.get_directory_sizes(scans[-2]["id"])
        curr = storage.get_directory_sizes(scans[-1]["id"])

        if not prev or not curr:
            return

        results = compare_scans(prev, curr, self.scan_root)

        # Update tree
        for item in self.tree.get_children():
            self.tree.delete(item)

        for r in results:
            sev_label = {"high": "🔴 高", "medium": "🟡 中", "low": "⚪ 低"}.get(r["severity"], "")
            tag = r["severity"] if r["severity"] in ("high", "medium", "low") else ""

            # Growth state label
            gs = r.get("growth_state", "unknown")
            if gs == "active":
                gs_label = "🟢 活跃增长"
            elif gs == "residual":
                gs_label = "⚫ 可能为残留"
                tag = "dimmed"  # dim residual entries
            else:
                gs_label = "⚪ 未知"

            delta_str = f"+{_fmt_size(r['delta'])}" if r["delta"] > 0 else _fmt_size(r["delta"])
            self.tree.insert(
                "", END,
                text=r["path"],
                values=(delta_str, _fmt_size(r["curr_size"]), r["software"], gs_label, sev_label),
                tags=(tag,) if tag else (),
            )

        # Update scan count
        self.lbl_scan_count.config(text=f"扫描次数: {self.scanner._scan_count}")
        self.lbl_last_scan.config(
            text=f"上次扫描: {_fmt_time(scans[-1]['timestamp'])}")

    def _update_free_space_display(self):
        free = _free_space(self.scan_root)
        self.lbl_free.config(text=f"{'C盘' if config.IS_WINDOWS else '磁盘'}剩余: {_fmt_size(free)}")

    def _update_chart(self):
        """Redraw the chart with scan timeseries data."""
        scans = storage.get_scan_timeseries(self.scan_root, limit=100)
        self.ax1.clear()

        if not scans:
            self._canvas.draw()
            return

        xs = list(range(len(scans)))
        # Free space over time: proxy via total_size in scan records
        # Actually, we need free space at each scan time. We didn't store that.
        # Use total_size from scans table as a proxy for "consumed space"
        with storage.get_connection() as conn:
            rows = conn.execute(
                "SELECT total_size FROM scans WHERE root_path = ? ORDER BY id ASC LIMIT 100",
                (self.scan_root,),
            ).fetchall()

        # We'll use the first scan's total as baseline, show growth
        total_sizes = [r[0] or 0 for r in rows]

        if total_sizes:
            self.ax1.plot(xs[:len(total_sizes)], total_sizes,
                          "b-o", markersize=4, linewidth=2, label="已扫描总大小")
            self.ax1.set_ylabel("已扫描大小", fontsize=8)
            self.ax1.legend(loc="upper left", fontsize=8)

        self.ax1.grid(True, alpha=0.3)
        self.ax1.set_xlabel("扫描次数", fontsize=8)
        self.ax1.yaxis.set_major_formatter(mticker.FuncFormatter(
            lambda v, _: _fmt_size(v)))

        # Selected path overlay
        if self.selected_path:
            path_data = storage.get_path_timeseries(self.scan_root, self.selected_path, limit=100)
            if path_data and len(path_data) >= 2:
                px = list(range(len(path_data)))
                py = [d["size"] for d in path_data]
                self.ax1.plot(px, py, "r--s", markersize=4, linewidth=1.5,
                              label=f"选中: {os.path.basename(self.selected_path)}")
                self.ax1.legend(loc="upper left", fontsize=8)

        self.fig.tight_layout()
        self._canvas.draw()

    def _check_and_notify(self):
        """Send desktop notification if a high-severity directory grew significantly."""
        scans = storage.get_scan_timeseries(self.scan_root, limit=200)
        if len(scans) < 2:
            return
        prev = storage.get_directory_sizes(scans[-2]["id"])
        curr = storage.get_directory_sizes(scans[-1]["id"])
        results = compare_scans(prev, curr, self.scan_root)

        now = time.time()
        for r in results[:5]:
            if r["severity"] != "high" or r["delta"] <= 0:
                continue
            if r.get("growth_state") == "residual":
                continue  # don't alert about stale/dead data
            sw = r["software"] or r["path"]
            last = self._last_notified_software.get(sw, 0)
            if now - last < 1800:  # Don't spam: max once per 30 min per item
                continue
            self._last_notified_software[sw] = now
            send_notification(
                "⚠ C盘空间预警",
                f"{sw}\n增长 {_fmt_size(r['delta'])}，当前 {_fmt_size(r['curr_size'])}",
            )
            break  # One notification per scan is enough

    def _schedule_next_gui_update(self):
        """Periodic GUI refresh during monitoring (every 30s to update free space)."""
        if not self.monitoring:
            return
        self._update_free_space_display()
        self.root.after(30000, self._schedule_next_gui_update)

    # ==================================================================
    # Event handlers
    # ==================================================================

    def _on_tree_select(self, event):
        sel = self.tree.selection()
        if sel:
            self.selected_path = self.tree.item(sel[0], "text")
            self._update_chart()
        else:
            self.selected_path = None

    def _on_interval_changed(self, event):
        self.scan_interval = self._parse_interval()

    def _parse_interval(self) -> int:
        val = self.cmb_interval.get()
        mapping = {
            "1 分钟": 60, "3 分钟": 180, "5 分钟": 300,
            "10 分钟": 600, "20 分钟": 1200, "30 分钟": 1800, "60 分钟": 3600,
        }
        return mapping.get(val, 300)

    def _open_settings(self):
        dlg = SettingsDialog(self.root, self.scan_interval, self.scan_root)
        self.root.wait_window(dlg)
        if dlg.result:
            self.scan_interval = dlg.result["interval"]
            self.scan_root = dlg.result["scan_root"]
            config.MIN_MEANINGFUL_DELTA_BYTES = dlg.result["min_delta_bytes"]
            # Update combobox
            for i, (label, secs) in enumerate([
                ("1 分钟", 60), ("3 分钟", 180), ("5 分钟", 300),
                ("10 分钟", 600), ("20 分钟", 1200), ("30 分钟", 1800), ("60 分钟", 3600),
            ]):
                if secs == self.scan_interval:
                    self.cmb_interval.current(i)
                    break
            self.interval_var.set(self.scan_interval // 60)

    def _export_report(self):
        """Export current results as a text file to the data directory."""
        scans = storage.get_scan_timeseries(self.scan_root, limit=200)
        if len(scans) < 2:
            messagebox.showinfo("提示", "需要至少完成2次扫描才能导出报告。")
            return

        prev = storage.get_directory_sizes(scans[-2]["id"])
        curr = storage.get_directory_sizes(scans[-1]["id"])
        results = compare_scans(prev, curr, self.scan_root)

        report_path = os.path.join(
            storage.get_data_dir(),
            f"report_{time.strftime('%Y%m%d_%H%M%S')}.txt",
        )
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(f"磁盘监控报告 — {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"扫描根目录: {self.scan_root}\n")
            f.write(f"扫描次数: {len(scans)}\n")
            f.write(f"磁盘剩余: {_fmt_size(_free_space(self.scan_root))}\n\n")
            f.write(f"{'排名':<5} {'增量':<12} {'当前大小':<12} {'状态':<16} {'关联软件':<22} {'路径'}\n")
            f.write("-" * 100 + "\n")
            for i, r in enumerate(results, 1):
                delta = f"+{_fmt_size(r['delta'])}" if r["delta"] > 0 else _fmt_size(r["delta"])
                gs = r.get("growth_state", "unknown")
                gs_label = "活跃增长" if gs == "active" else ("可能为残留" if gs == "residual" else "未知")
                f.write(f"{i:<5} {delta:<12} {_fmt_size(r['curr_size']):<12} "
                        f"{gs_label:<16} {r['software']:<22} {r['path']}\n")
            f.write("\n— 由 C盘空间监控诊断工具 生成 —\n")

        messagebox.showinfo("导出成功", f"报告已保存到:\n{report_path}")

    def _on_close(self):
        if self.monitoring:
            if messagebox.askyesno("确认退出", "监控正在运行中，确定要退出吗？"):
                self.stop_monitoring()
                self.root.destroy()
        else:
            self.root.destroy()
