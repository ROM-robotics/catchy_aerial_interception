from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from ulg_to_csv import ExitCode, convert_ulg_to_csv, parse_args, resolve_source_directories

# Color Profile 1 Rules (03_python_gui_rules.md)
CP1_BTN_BG = "#2AFEFF"
CP1_BTN_ACTIVE_BG = "#6BFEFF"
CP1_BTN_FG = "#212B44"
CP1_DISABLED_BTN_BG = "#2C3959"
CP1_BG = "#212B44"
CP1_SURFACE_BG = "#182034"
CP1_BORDER = "#364463"
CP1_LABEL_FG = "#5C6881"
CP1_VALUE_FG = "#E2E8F0"

# Luxury red button (delete action)
LUXURY_RED_BG = "#A4161A"
LUXURY_RED_ACTIVE_BG = "#C41E22"
LUXURY_RED_FG = "#FFFFFF"
LUXURY_RED_DISABLED_BG = "#5A2A2D"


def ensure_repo_root_cwd(repo_root: Path = REPO_ROOT) -> None:
    """Enforce 03_python_gui_rules.md: Python GUI scripts must run from repo root."""
    cwd = Path.cwd().resolve()
    expected = repo_root.resolve()
    if cwd != expected:
        try:
            rel_script = Path(__file__).resolve().relative_to(expected)
        except ValueError:
            rel_script = Path(__file__).resolve()
        raise SystemExit(
            f"[GUI Rule Error] Python GUI scripts must be run from repo root '{expected.name}':\n"
            f"  Current directory : {cwd}\n"
            f"  Expected root     : {expected}\n"
            f"  Run command       : cd {expected} && python3 {rel_script}"
        )


def _apply_consistent_titlebar(win: tk.Misc) -> None:
    """Apply consistent dark titlebar decoration and #212B44 window background."""
    try:
        win.configure(background=CP1_BG)  # type: ignore[call-arg]
    except Exception:  # noqa: BLE001
        pass
    win.update_idletasks()
    if sys.platform.startswith("linux"):
        try:
            wid = hex(int(win.winfo_id()))
            subprocess.run(
                [
                    "xprop",
                    "-id",
                    wid,
                    "-f",
                    "_GTK_THEME_VARIANT",
                    "8u",
                    "-set",
                    "_GTK_THEME_VARIANT",
                    "dark",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        except Exception:  # noqa: BLE001
            pass


def _apply_color_profile_1_style(root: tk.Misc) -> None:
    """Configure ttk.Style strictly to Color Profile 1 (#2AFEFF button, #212B44 bg, #5C6881 label)."""
    _apply_consistent_titlebar(root)
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:  # noqa: BLE001
        pass

    style.configure(".", background=CP1_BG, foreground=CP1_LABEL_FG, font=("Ubuntu", 11))
    style.configure("TFrame", background=CP1_BG)
    style.configure(
        "TLabelframe",
        background=CP1_BG,
        bordercolor=CP1_BORDER,
        lightcolor=CP1_BORDER,
        darkcolor=CP1_BORDER,
    )
    style.configure(
        "TLabelframe.Label",
        background=CP1_BG,
        foreground=CP1_LABEL_FG,
        font=("Ubuntu", 11, "bold"),
    )
    style.configure("TLabel", background=CP1_BG, foreground=CP1_LABEL_FG, font=("Ubuntu", 11))
    style.configure(
        "TEntry",
        fieldbackground=CP1_SURFACE_BG,
        foreground=CP1_VALUE_FG,
        insertcolor=CP1_BTN_BG,
        bordercolor=CP1_BORDER,
        lightcolor=CP1_BORDER,
        darkcolor=CP1_BORDER,
        padding=(8, 6),
    )
    style.configure(
        "Treeview",
        background=CP1_SURFACE_BG,
        fieldbackground=CP1_SURFACE_BG,
        foreground=CP1_VALUE_FG,
        bordercolor=CP1_BORDER,
        rowheight=34,
        font=("Ubuntu", 10),
    )
    style.map(
        "Treeview",
        background=[("selected", CP1_BTN_BG)],
        foreground=[("selected", CP1_BTN_FG)],
    )
    style.configure(
        "Treeview.Heading",
        background=CP1_BG,
        foreground=CP1_LABEL_FG,
        bordercolor=CP1_BORDER,
        font=("Ubuntu", 10, "bold"),
        padding=(8, 6),
    )
    for sb_orient in ("Vertical.TScrollbar", "Horizontal.TScrollbar"):
        style.configure(
            sb_orient,
            background=CP1_BORDER,
            troughcolor=CP1_SURFACE_BG,
            bordercolor=CP1_BG,
            arrowcolor=CP1_BTN_BG,
        )


def _maximize_tk_window(win: tk.Misc) -> None:
    """Maximize a Tkinter window immediately on startup."""
    _apply_consistent_titlebar(win)
    sw = max(1024, int(win.winfo_screenwidth()))
    sh = max(700, int(win.winfo_screenheight()))
    win.geometry(f"{sw}x{sh}+0+0")  # type: ignore[attr-defined]
    for fn in (
        lambda: win.attributes("-zoomed", True),  # type: ignore[attr-defined]
        lambda: win.state("zoomed"),  # type: ignore[attr-defined]
    ):
        try:
            fn()
            break
        except Exception:  # noqa: BLE001
            continue


def _open_centered_half_dialog(parent: tk.Misc, title: str) -> tk.Toplevel:
    """Create a modal Toplevel sized to half of the maximized parent window and centered."""
    parent.update_idletasks()
    pw = int(parent.winfo_width())
    ph = int(parent.winfo_height())
    if pw < 400 or ph < 300:
        pw = int(parent.winfo_screenwidth())
        ph = int(parent.winfo_screenheight())
        px, py = 0, 0
    else:
        px = int(parent.winfo_rootx())
        py = int(parent.winfo_rooty())

    dw = max(520, pw // 2)
    dh = max(360, ph // 2)
    dx = px + (pw - dw) // 2
    dy = py + (ph - dh) // 2

    dlg = tk.Toplevel(parent)
    dlg.title(title)
    dlg.transient(parent)  # type: ignore[arg-type]
    dlg.geometry(f"{dw}x{dh}+{dx}+{dy}")
    dlg.resizable(True, True)
    _apply_consistent_titlebar(dlg)
    dlg.grab_set()
    dlg.focus_set()
    return dlg


def _make_cp1_btn(
    parent: tk.Misc,
    text: str,
    command,
    enabled: bool = True,
    padx: int = 22,
    pady: int = 11,
    font_size: int = 10,
    min_width: int = 12,
) -> tk.Button:
    return tk.Button(
        parent,
        text=text,
        command=command,
        width=max(min_width, len(text) + 2),
        state="normal" if enabled else "disabled",
        background=CP1_BTN_BG if enabled else CP1_DISABLED_BTN_BG,
        foreground=CP1_BTN_FG,
        activebackground=CP1_BTN_ACTIVE_BG,
        activeforeground=CP1_BTN_FG,
        disabledforeground=CP1_LABEL_FG,
        padx=padx,
        pady=pady,
        anchor="center",
        justify="center",
        relief="flat",
        borderwidth=0,
        highlightthickness=0,
        font=("Ubuntu", font_size, "bold"),
        cursor="hand2" if enabled else "arrow",
    )


def _make_luxury_red_btn(
    parent: tk.Misc,
    text: str,
    command,
    enabled: bool = True,
    padx: int = 22,
    pady: int = 11,
    font_size: int = 10,
    min_width: int = 12,
) -> tk.Button:
    return tk.Button(
        parent,
        text=text,
        command=command,
        width=max(min_width, len(text) + 2),
        state="normal" if enabled else "disabled",
        background=LUXURY_RED_BG if enabled else LUXURY_RED_DISABLED_BG,
        foreground=LUXURY_RED_FG,
        activebackground=LUXURY_RED_ACTIVE_BG,
        activeforeground=LUXURY_RED_FG,
        disabledforeground=CP1_LABEL_FG,
        padx=padx,
        pady=pady,
        anchor="center",
        justify="center",
        relief="flat",
        borderwidth=0,
        highlightthickness=0,
        font=("Ubuntu", font_size, "bold"),
        cursor="hand2" if enabled else "arrow",
    )


def _set_cp1_btn_state(btn: tk.Button, enabled: bool) -> None:
    btn.configure(
        state="normal" if enabled else "disabled",
        background=CP1_BTN_BG if enabled else CP1_DISABLED_BTN_BG,
        cursor="hand2" if enabled else "arrow",
    )


def _set_luxury_red_btn_state(btn: tk.Button, enabled: bool) -> None:
    btn.configure(
        state="normal" if enabled else "disabled",
        background=LUXURY_RED_BG if enabled else LUXURY_RED_DISABLED_BG,
        cursor="hand2" if enabled else "arrow",
    )


def _ask_directory_half_dialog(parent: tk.Misc, title: str, initialdir: str) -> str:
    """Half-size centered folder explorer replacing tiny native filedialog.askdirectory."""
    dlg = _open_centered_half_dialog(parent, title)
    chosen = {"path": ""}

    start_path = Path(initialdir).expanduser()
    if not start_path.is_dir():
        start_path = REPO_ROOT if REPO_ROOT.is_dir() else Path.home()
    cur_dir = {"path": start_path.resolve()}

    outer = ttk.Frame(dlg, padding=14)
    outer.grid(row=0, column=0, sticky="nsew")
    dlg.rowconfigure(0, weight=1)
    dlg.columnconfigure(0, weight=1)
    outer.columnconfigure(0, weight=1)
    outer.rowconfigure(1, weight=1)

    nav = ttk.Frame(outer)
    nav.grid(row=0, column=0, sticky="ew", pady=(0, 10))
    nav.columnconfigure(1, weight=1)
    ttk.Label(nav, text="Location:", font=("Ubuntu", 10, "bold"), foreground=CP1_LABEL_FG).grid(row=0, column=0, padx=(0, 8))
    dir_var = tk.StringVar(master=dlg, value=str(cur_dir["path"]))
    dir_entry = ttk.Entry(nav, textvariable=dir_var)
    dir_entry.grid(row=0, column=1, sticky="ew", padx=(0, 8))

    list_frame = ttk.Frame(outer)
    list_frame.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
    list_frame.rowconfigure(0, weight=1)
    list_frame.columnconfigure(0, weight=1)

    tree = ttk.Treeview(list_frame, columns=("name",), show="headings", selectmode="browse")
    tree.heading("name", text="Folders (double-click to open)")
    tree.column("name", anchor="w")
    tree.grid(row=0, column=0, sticky="nsew")
    vsb = ttk.Scrollbar(list_frame, orient="vertical", command=tree.yview)
    vsb.grid(row=0, column=1, sticky="ns")
    tree.configure(yscrollcommand=vsb.set)

    sel_row = ttk.Frame(outer)
    sel_row.grid(row=2, column=0, sticky="ew", pady=(0, 12))
    sel_row.columnconfigure(1, weight=1)
    ttk.Label(sel_row, text="Selected Folder:", font=("Ubuntu", 10, "bold"), foreground=CP1_LABEL_FG).grid(row=0, column=0, padx=(0, 8))
    sel_var = tk.StringVar(master=dlg, value=str(cur_dir["path"]))
    ttk.Entry(sel_row, textvariable=sel_var).grid(row=0, column=1, sticky="ew")

    item_paths: dict[str, Path] = {}

    def populate(target: Path) -> None:
        if not target.is_dir():
            return
        cur_dir["path"] = target.resolve()
        dir_var.set(str(cur_dir["path"]))
        sel_var.set(str(cur_dir["path"]))
        tree.delete(*tree.get_children())
        item_paths.clear()
        try:
            subdirs = sorted(
                (p for p in cur_dir["path"].iterdir() if p.is_dir() and not p.name.startswith(".")),
                key=lambda p: p.name.lower(),
            )
        except OSError:
            subdirs = []
        for sub in subdirs:
            iid = tree.insert("", "end", values=(f"📁  {sub.name}",))
            item_paths[iid] = sub

    def go_entered(*_) -> None:
        cand = Path(dir_var.get().strip()).expanduser()
        if cand.is_dir():
            populate(cand)

    def go_up() -> None:
        populate(cur_dir["path"].parent)

    _make_cp1_btn(nav, "Go", go_entered, padx=16, pady=8, font_size=10, min_width=8).grid(row=0, column=2, padx=5, pady=4)
    _make_cp1_btn(nav, "⬆ Up", go_up, padx=16, pady=8, font_size=10, min_width=9).grid(row=0, column=3, padx=5, pady=4)
    _make_cp1_btn(nav, "Repo Root", lambda: populate(REPO_ROOT), padx=16, pady=8, font_size=10, min_width=11).grid(row=0, column=4, padx=5, pady=4)

    def on_select(*_) -> None:
        sel = tree.selection()
        if sel and sel[0] in item_paths:
            sel_var.set(str(item_paths[sel[0]]))

    def on_double_click(*_) -> None:
        sel = tree.selection()
        if sel and sel[0] in item_paths:
            populate(item_paths[sel[0]])

    def accept() -> None:
        raw = sel_var.get().strip()
        if raw:
            chosen["path"] = str(Path(raw).expanduser())
        dlg.destroy()

    dir_entry.bind("<Return>", go_entered)
    tree.bind("<<TreeviewSelect>>", on_select)
    tree.bind("<Double-1>", on_double_click)
    dlg.bind("<Escape>", lambda _e: dlg.destroy())

    btns = ttk.Frame(outer)
    btns.grid(row=3, column=0, sticky="e")
    btns.columnconfigure(0, weight=1, uniform="dlg_btns")
    btns.columnconfigure(1, weight=1, uniform="dlg_btns")
    _make_cp1_btn(btns, "Select Folder", accept, padx=24, pady=10, font_size=10, min_width=14).grid(row=0, column=0, padx=6, pady=4, sticky="ew")
    _make_cp1_btn(btns, "Cancel", dlg.destroy, padx=24, pady=10, font_size=10, min_width=14).grid(row=0, column=1, padx=6, pady=4, sticky="ew")

    populate(cur_dir["path"])
    dlg.wait_window()
    return chosen["path"]


class QueueWriter:
    def __init__(self, output_queue: queue.Queue[str | ExitCode]):
        self.output_queue = output_queue

    def write(self, text):
        if text:
            self.output_queue.put(text)
        return len(text)

    def flush(self):
        pass


class UlgToCsvGui:
    def __init__(self, root, source_patterns, destination):
        self.root = root
        self.log_queue: queue.Queue[str | ExitCode | tuple[str, object]] = queue.Queue()
        self.conversion_running = False
        self.deletion_running = False
        self.exit_code = ExitCode.CANCELLED

        root.title("B Y N T E C H px4 flight ulg to csv converter")
        root.resizable(True, True)
        _apply_color_profile_1_style(root)
        _maximize_tk_window(root)
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        root.bind("<Unmap>", self.on_unmap, add="+")

        main = ttk.Frame(root, padding=20)
        main.grid(row=0, column=0, sticky="nsew")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(3, weight=1)

        ttk.Label(main, text="Source:", foreground=CP1_LABEL_FG, font=("Ubuntu", 11, "bold")).grid(
            row=0, column=0, padx=(0, 12), pady=8, sticky="w"
        )
        self.source_var = tk.StringVar(value="; ".join(source_patterns))
        self.source_entry = ttk.Entry(main, textvariable=self.source_var)
        self.source_entry.grid(row=0, column=1, padx=(0, 10), pady=8, sticky="ew")
        self.source_browse_button = _make_cp1_btn(
            main, text="Browse...", command=self.browse_source, padx=20, pady=10, font_size=10, min_width=14
        )
        self.source_browse_button.grid(
            row=0, column=2, padx=8, pady=8, sticky="ew"
        )

        ttk.Label(main, text="Destination:", foreground=CP1_LABEL_FG, font=("Ubuntu", 11, "bold")).grid(
            row=1, column=0, padx=(0, 12), pady=8, sticky="w"
        )
        self.destination_var = tk.StringVar(value=destination)
        self.destination_entry = ttk.Entry(main, textvariable=self.destination_var)
        self.destination_entry.grid(row=1, column=1, padx=(0, 10), pady=8, sticky="ew")
        self.destination_browse_button = _make_cp1_btn(
            main, text="Browse...", command=self.browse_destination, padx=20, pady=10, font_size=10, min_width=14
        )
        self.destination_browse_button.grid(
            row=1, column=2, padx=8, pady=8, sticky="ew"
        )

        actions = ttk.Frame(main)
        actions.grid(row=2, column=0, columnspan=3, pady=(14, 16))
        actions.columnconfigure(0, weight=1, uniform="action_btns")
        actions.columnconfigure(1, weight=1, uniform="action_btns")

        self.convert_button = _make_cp1_btn(
            actions,
            text="Convert PX4 ULG to CSV",
            command=self.start_conversion,
            padx=32,
            pady=12,
            font_size=11,
            min_width=26,
        )
        self.convert_button.grid(row=0, column=0, padx=10, pady=4, sticky="ew")

        self.delete_button = _make_luxury_red_btn(
            actions,
            text="Delete PX4 ULG Logs",
            command=self.confirm_delete_ulg_logs,
            padx=32,
            pady=12,
            font_size=11,
            min_width=26,
        )
        self.delete_button.grid(row=0, column=1, padx=10, pady=4, sticky="ew")

        log_frame = ttk.LabelFrame(main, text="Log", padding=8)
        log_frame.grid(row=3, column=0, columnspan=3, sticky="nsew")
        log_frame.rowconfigure(0, weight=1)
        log_frame.columnconfigure(0, weight=1)

        self.log_text = tk.Text(
            log_frame,
            wrap="word",
            state="disabled",
            background=CP1_SURFACE_BG,
            foreground=CP1_VALUE_FG,
            insertbackground=CP1_BTN_BG,
            highlightthickness=0,
            borderwidth=1,
            relief="solid",
            font=("Ubuntu Mono", 10),
            padx=10,
            pady=8,
        )
        self.log_text.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.log_text.configure(yscrollcommand=scrollbar.set)

        self.root.after(100, self.process_log_queue)

    @staticmethod
    def initial_directory(value):
        candidate = Path(value).expanduser()
        if candidate.is_dir():
            return str(candidate)
        if candidate.parent.is_dir():
            return str(candidate.parent)
        return str(Path.cwd())

    def browse_source(self):
        selected = _ask_directory_half_dialog(
            parent=self.root,
            title="Select source directory",
            initialdir=self.initial_directory(self.source_var.get()),
        )
        if selected:
            self.source_var.set(selected)

    def browse_destination(self):
        selected = _ask_directory_half_dialog(
            parent=self.root,
            title="Select destination directory",
            initialdir=self.initial_directory(self.destination_var.get()),
        )
        if selected:
            self.destination_var.set(selected)

    def start_conversion(self):
        source_patterns = [
            item.strip() for item in self.source_var.get().split(";") if item.strip()
        ] or ["."]
        destination = self.destination_var.get().strip() or "."

        self.conversion_running = True
        self.set_conversion_controls_enabled(False)
        self.append_log("Starting conversion...\n")
        worker = threading.Thread(
            target=self.run_conversion,
            args=(source_patterns, destination),
            daemon=True,
        )
        try:
            worker.start()
        except RuntimeError as exc:
            self.log_queue.put(f"Could not start conversion: {exc}\n")
            self.log_queue.put(ExitCode.CONVERSION_ERROR)

    def run_conversion(self, source_patterns, destination):
        writer = QueueWriter(self.log_queue)
        result = ExitCode.CONVERSION_ERROR
        try:
            with redirect_stdout(writer), redirect_stderr(writer):
                result = convert_ulg_to_csv(source_patterns, destination)
        except OSError as exc:
            self.log_queue.put(f"Conversion failed: {exc}\n")
        finally:
            self.log_queue.put(("convert_done", result))

    def _collect_ulg_files(self, source_patterns):
        source_dirs = resolve_source_directories(source_patterns)
        ulg_files = []
        for directory in source_dirs:
            if not directory.exists():
                self.log_queue.put(f"Source directory does not exist: {directory}\n")
                continue
            if not directory.is_dir():
                self.log_queue.put(f"Source path is not a directory: {directory}\n")
                continue
            found = [path for path in directory.rglob("*.ulg") if path.is_file()]
            if not found:
                found = [path for path in directory.glob("*.ulg") if path.is_file()]
            ulg_files.extend(sorted(found))

        seen = set()
        unique = []
        for path in ulg_files:
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            unique.append(path)
        return unique

    def confirm_delete_ulg_logs(self):
        if self.conversion_running or self.deletion_running:
            return
        source_patterns = [
            item.strip() for item in self.source_var.get().split(";") if item.strip()
        ] or ["."]
        dlg = _open_centered_half_dialog(self.root, "Confirm Delete PX4 ULG Logs")
        result = {"confirmed": False}

        outer = ttk.Frame(dlg, padding=20)
        outer.grid(row=0, column=0, sticky="nsew")
        dlg.rowconfigure(0, weight=1)
        dlg.columnconfigure(0, weight=1)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(1, weight=1)

        ttk.Label(
            outer,
            text="Delete all PX4 .ulg log files?",
            font=("Ubuntu", 14, "bold"),
            foreground=CP1_VALUE_FG,
            background=CP1_BG,
        ).grid(row=0, column=0, sticky="w", pady=(0, 10))

        src_text = "; ".join(source_patterns)
        msg = (
            "This will permanently delete every .ulg file found under the source path(s):\n\n"
            f"{src_text}\n\n"
            "This action cannot be undone."
        )
        box = tk.Text(
            outer,
            wrap="word",
            height=10,
            background=CP1_SURFACE_BG,
            foreground=CP1_VALUE_FG,
            highlightthickness=0,
            borderwidth=1,
            relief="solid",
            font=("Ubuntu Mono", 10),
            padx=10,
            pady=8,
        )
        box.insert("1.0", msg)
        box.configure(state="disabled")
        box.grid(row=1, column=0, sticky="nsew", pady=(0, 14))

        btns = ttk.Frame(outer)
        btns.grid(row=2, column=0, sticky="e")
        btns.columnconfigure(0, weight=1, uniform="del_btns")
        btns.columnconfigure(1, weight=1, uniform="del_btns")

        def do_confirm():
            result["confirmed"] = True
            dlg.destroy()

        _make_luxury_red_btn(
            btns, "Delete All ULG Logs", do_confirm, padx=24, pady=10, font_size=10, min_width=20
        ).grid(row=0, column=0, padx=6, pady=4, sticky="ew")
        _make_cp1_btn(
            btns, "Cancel", dlg.destroy, padx=24, pady=10, font_size=10, min_width=14
        ).grid(row=0, column=1, padx=6, pady=4, sticky="ew")

        dlg.wait_window()
        if result["confirmed"]:
            self.start_delete_ulg_logs(source_patterns)

    def start_delete_ulg_logs(self, source_patterns):
        self.deletion_running = True
        self.set_conversion_controls_enabled(False)
        self.append_log("Starting PX4 ULG log deletion...\n")
        worker = threading.Thread(
            target=self.run_delete_ulg_logs,
            args=(source_patterns,),
            daemon=True,
        )
        try:
            worker.start()
        except RuntimeError as exc:
            self.log_queue.put(f"Could not start deletion: {exc}\n")
            self.log_queue.put(("delete_done", ExitCode.CONVERSION_ERROR))

    def run_delete_ulg_logs(self, source_patterns):
        result = ExitCode.COMPLETE
        try:
            ulg_files = self._collect_ulg_files(source_patterns)
            if not ulg_files:
                self.log_queue.put("No .ulg files found to delete.\n")
                self.log_queue.put(("delete_done", ExitCode.NO_INPUT))
                return
            self.log_queue.put(f"Found {len(ulg_files)} .ulg file(s) to delete.\n")
            deleted = 0
            for path in ulg_files:
                try:
                    path.unlink()
                    deleted += 1
                    self.log_queue.put(f"Deleted: {path}\n")
                except OSError as exc:
                    self.log_queue.put(f"Failed to delete {path}: {exc}\n")
                    result = ExitCode.CONVERSION_ERROR
            self.log_queue.put(f"Deleted {deleted}/{len(ulg_files)} .ulg file(s).\n")
        except Exception as exc:  # noqa: BLE001
            self.log_queue.put(f"Deletion failed: {exc}\n")
            result = ExitCode.CONVERSION_ERROR
        finally:
            self.log_queue.put(("delete_done", result))

    def process_log_queue(self):
        try:
            while True:
                message = self.log_queue.get_nowait()
                if isinstance(message, str):
                    self.append_log(message)
                    continue

                action = "convert_done"
                code = message
                if isinstance(message, tuple) and len(message) == 2:
                    action, code = message

                if not isinstance(code, ExitCode):
                    continue

                self.exit_code = code
                if action == "delete_done":
                    self.deletion_running = False
                    self.set_conversion_controls_enabled(True)
                    if code == ExitCode.COMPLETE:
                        self.append_log("Deletion completed successfully.\n")
                    elif code == ExitCode.NO_INPUT:
                        self.append_log("Deletion stopped: No .ulg files found.\n")
                    else:
                        self.append_log("Deletion failed.\n")
                else:
                    self.conversion_running = False
                    self.set_conversion_controls_enabled(True)
                    if code == ExitCode.COMPLETE:
                        self.append_log("Conversion completed successfully.\n")
                    elif code == ExitCode.NO_INPUT:
                        self.append_log("Conversion stopped: No .ulg files found.\n")
                    else:
                        self.append_log("Conversion failed.\n")
        except queue.Empty:
            pass
        self.root.after(100, self.process_log_queue)

    def append_log(self, text):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", text)
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def on_close(self):
        if self.conversion_running or self.deletion_running:
            self.append_log("An operation is in progress; wait before closing.\n")
            return
        self.root.destroy()

    def on_unmap(self, event):
        if (
            event.widget is self.root
            and (self.conversion_running or self.deletion_running)
            and self.root.state() == "iconic"
        ):
            self.append_log("Minimize is unavailable while an operation is running.\n")
            self.root.after_idle(self.root.deiconify)

    def set_conversion_controls_enabled(self, enabled):
        state = "normal" if enabled else "disabled"
        for entry_widget in (self.source_entry, self.destination_entry):
            entry_widget.configure(state=state)
        for btn_widget in (
            self.source_browse_button,
            self.destination_browse_button,
            self.convert_button,
        ):
            _set_cp1_btn_state(btn_widget, enabled)
        _set_luxury_red_btn_state(self.delete_button, enabled)


def main() -> ExitCode:
    ensure_repo_root_cwd()
    source_patterns, destination = parse_args()
    root = tk.Tk()
    app = UlgToCsvGui(root, source_patterns, destination)
    root.mainloop()
    return app.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
