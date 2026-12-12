"""Trellis Badge Setup - make your own nametag and load it onto the badge.

    python badge_setup.py

Needs Python 3.8+ with Pillow and mpremote:   pip install pillow mpremote
Your badge set is kept in a folder (default: Documents/TrellisBadge): config.json + img/*.bit
Plugging in a badge loads what's on it into its own folder (Documents/TrellisBadge/badges/<name>),
recognised by the badge's chip id, so there's no need to find the files again.
"""
import json, os, queue, re, shutil, string, subprocess, sys, tempfile, threading, time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from PIL import Image, ImageEnhance, ImageOps, ImageTk

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "tools"))
sys.path.insert(0, str(HERE))               # stand-alone copy: badge_render.py sits next to this file
import badge_render as br  # noqa: E402

DEVICE = HERE / "device"
UF2_DIR = HERE / "micropython"
DEFAULT_WS = Path.home() / "Documents" / "TrellisBadge"
PHOTO_SIZE, ICON_SIZE, SMALL_ICON = (104, 128), (44, 44), (32, 32)
EINK_WHITE, EINK_BLACK = (232, 230, 222), (28, 28, 30)

TEMPLATE = {
    "badges": [{"company": "Your Lab", "name": "Your Name",
                "details": ["What you work on", "or how to reach you"],
                "icon": "/img/icon-trellis.bit"}],
    "statuses": ["Experiment running - please don't touch", "Do not disturb", "In the cleanroom",
                 "At the microscope", "Back in 10 minutes", "Happy to help - just ask"],
    "status_templates": ["Back in {min} min", "Back at {time}", "Gel running until {time}",
                         "Incubating until {time}", "Centrifuge done at {time}", "In a meeting until {time}"],
    "timer_presets": [30, 60, 120, 180, 300, 600, 900, 1200, 1800, 2700, 3600, 5400, 7200],
    "counter_labels": ["A", "B"], "idle_home_s": 90, "max_partials": 150, "alarm_flash_s": 60,
}


# --------------------------------------------------------------------------- helpers
def slug(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s[:24] or "image"


def parse_presets(text):
    """'30s, 1, 5m, 90, 1h' -> seconds. Bare numbers are minutes."""
    out = []
    for tok in re.split(r"[,\s]+", text.strip()):
        if not tok:
            continue
        m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(s|sec|m|min|h)?", tok.lower())
        if not m:
            raise ValueError("can't read %r (use e.g. 30s, 5, 5m, 1h)" % tok)
        v, u = float(m.group(1)), m.group(2) or "m"
        out.append(int(v * {"s": 1, "sec": 1, "m": 60, "min": 60, "h": 3600}[u]))
    if not out:
        raise ValueError("add at least one preset")
    return out


def fmt_presets(secs):
    parts = []
    for s in secs:
        if s % 3600 == 0:
            parts.append("%dh" % (s // 3600))
        elif s % 60 == 0:
            parts.append("%d" % (s // 60))
        else:
            parts.append("%ds" % s)
    return ", ".join(parts)


def bit_size(path):
    try:
        d = open(path, "rb").read(4)
        return d[0] | d[1] << 8, d[2] | d[3] << 8
    except OSError:
        return None


BAYER4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def to_mask(gray, method, threshold=128):
    """Greyscale PIL image -> '1' mask with ink (black) = 1."""
    w, h = gray.size
    if method == "Floyd-Steinberg (photos)":
        bw = gray.convert("1").convert("L")                      # PIL dithers by default
        ink = bw.point(lambda v: 255 if v == 0 else 0)
    elif method == "Ordered (smooth shading)":
        src = gray.load()
        ink = Image.new("L", (w, h), 0)
        dst = ink.load()
        for y in range(h):
            row = BAYER4[y & 3]
            for x in range(w):
                if src[x, y] < (row[x & 3] + 0.5) * 16:
                    dst[x, y] = 255
    else:                                                        # threshold (logos, icons)
        ink = gray.point(lambda v: 255 if v < threshold else 0)
    return ink.convert("1", dither=Image.Dither.NONE)


def mask_to_display(mask, scale):
    """ink mask -> RGB e-ink look, scaled."""
    im = Image.new("RGB", mask.size, EINK_WHITE)
    im.paste(EINK_BLACK, (0, 0), mask)
    return im.resize((mask.size[0] * scale, mask.size[1] * scale), Image.NEAREST)


def screen_to_display(im_l, scale):
    rgb = Image.new("RGB", im_l.size, EINK_WHITE)
    rgb.paste(EINK_BLACK, (0, 0), im_l.point(lambda v: 255 if v < 128 else 0).convert("1"))
    return rgb.resize((im_l.size[0] * scale, im_l.size[1] * scale), Image.NEAREST)


def find_badges():
    """[(port, badge id)] of connected badges. MicroPython reports the RP2040's unique id as the
    USB serial number, so the id tells badges apart even when they swap COM ports."""
    try:
        from serial.tools import list_ports
    except ImportError:
        return []
    return [(p.device, p.serial_number or p.device) for p in list_ports.comports() if p.vid == 0x2E8A]


def find_badge_ports():
    return [d for d, _ in find_badges()]


def badge_id_for(port):
    for d, s in find_badges():
        if d == port:
            return s
    return None


def from_badge_dir():
    """Fonts and icon library copied from a badge, for computers without the firmware folder."""
    return DEFAULT_WS / ".from_badge"


def font_dir():
    d = DEVICE / "fonts"
    return d if (d / "s14.fnt").exists() else from_badge_dir() / "fonts"


def have_fonts():
    return (font_dir() / "s14.fnt").exists()


def use_fonts():
    """Point the preview renderer at the fonts (the firmware folder's, or the ones from a badge)."""
    d = str(font_dir())
    if br.FONT_DIR != d:
        br.FONT_DIR = d
        br._fonts.clear()
    return have_fonts()


def library_icons():
    """Generic icons people can pick: the firmware folder's, else the ones copied from a badge."""
    own = sorted(DEVICE.glob("img/icon-*.bit"))
    return own or sorted((from_badge_dir() / "icons").glob("icon-*.bit"))


def badges_root():
    return DEFAULT_WS / "badges"          # one folder per badge, found again by its id


def badge_map():
    """{badge id: folder} remembered from earlier loads/sends."""
    try:
        m = json.loads((DEFAULT_WS / "badges.json").read_text())
    except Exception:
        return {}
    return {k: v for k, v in m.items() if (Path(v) / "config.json").exists()}


def remember_badge(bid, folder):
    m = badge_map()
    m[bid] = str(folder)
    DEFAULT_WS.mkdir(parents=True, exist_ok=True)
    (DEFAULT_WS / "badges.json").write_text(json.dumps(m, indent=2))


def set_signature(folder):
    """What the badge would get from this folder: config (minus editor keys) + its pictures."""
    try:
        cfg = json.loads((Path(folder) / "config.json").read_text())
    except Exception:
        return None
    cfg = {k: v for k, v in cfg.items() if not k.startswith("_")}
    for k, v in TEMPLATE.items():               # older sets lack newer keys: compare with defaults filled in
        cfg.setdefault(k, v)
    pics = {}
    for b in cfg.get("badges", []):
        for p in [b.get("image"), b.get("icon")] + list(b.get("footer_icons") or []):
            if p:
                f = Path(folder) / "img" / os.path.basename(p)
                pics[os.path.basename(p)] = f.read_bytes() if f.exists() else None
    return json.dumps(cfg, sort_keys=True), pics


def find_bootsel_drive():
    if os.name == "nt":
        roots = ["%s:\\" % c for c in string.ascii_uppercase]
    else:
        roots = [str(p) for base in ("/media", "/run/media", "/Volumes") if os.path.isdir(base)
                 for p in Path(base).rglob("RPI-RP2")]
    for r in roots:
        try:
            if "RPI-RP2" in open(os.path.join(r, "INFO_UF2.TXT")).read():
                return r
        except OSError:
            pass
    return None


# --------------------------------------------------------------------------- image import dialog
class ImageDialog(tk.Toplevel):
    """Crop / scale / dither a picture into a 1-bit .bit image of a fixed size."""

    def __init__(self, master, src_path, size, kind):
        super().__init__(master)
        self.title("Import %s - %s" % (kind, os.path.basename(src_path)))
        self.transient(master)
        self.result = None
        self.size = size
        im = ImageOps.exif_transpose(Image.open(src_path))
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
            im = Image.alpha_composite(bg, im)
        self.src = im.convert("L")
        photo = kind == "photo"
        self.v = {
            "zoom": tk.DoubleVar(value=1.0), "x": tk.DoubleVar(value=0.0), "y": tk.DoubleVar(value=0.0),
            "bright": tk.DoubleVar(value=1.05 if photo else 1.0), "contrast": tk.DoubleVar(value=1.3 if photo else 1.0),
            "thr": tk.IntVar(value=128), "invert": tk.BooleanVar(value=False),
            "method": tk.StringVar(value="Floyd-Steinberg (photos)" if photo else "Threshold (logos, icons)"),
        }
        frm = ttk.Frame(self, padding=10)
        frm.pack(fill="both", expand=True)
        self.prev = ttk.Label(frm)
        self.prev.grid(row=0, column=0, rowspan=10, padx=(0, 12), sticky="n")
        self.orig = ttk.Label(frm)
        self.orig.grid(row=10, column=0, sticky="n")
        rows = [("Zoom", "zoom", 1.0, 4.0), ("Left / right", "x", -1.0, 1.0), ("Up / down", "y", -1.0, 1.0),
                ("Brightness", "bright", 0.3, 2.0), ("Contrast", "contrast", 0.3, 3.0), ("Threshold", "thr", 10, 245)]
        for i, (lbl, key, lo, hi) in enumerate(rows):
            ttk.Label(frm, text=lbl).grid(row=i, column=1, sticky="w")
            ttk.Scale(frm, from_=lo, to=hi, variable=self.v[key], length=220,
                      command=lambda _=None: self.update_preview()).grid(row=i, column=2, sticky="we")
        ttk.Label(frm, text="Style").grid(row=6, column=1, sticky="w")
        cb = ttk.Combobox(frm, textvariable=self.v["method"], state="readonly", width=28,
                          values=["Floyd-Steinberg (photos)", "Ordered (smooth shading)", "Threshold (logos, icons)"])
        cb.grid(row=6, column=2, sticky="w")
        cb.bind("<<ComboboxSelected>>", lambda e: self.update_preview())
        ttk.Checkbutton(frm, text="Invert (swap black and white)", variable=self.v["invert"],
                        command=self.update_preview).grid(row=7, column=2, sticky="w")
        ttk.Label(frm, text="%d x %d pixels on the badge" % size, foreground="#666").grid(row=8, column=2, sticky="w")
        bf = ttk.Frame(frm)
        bf.grid(row=9, column=1, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(bf, text="Cancel", command=self.destroy).pack(side="right")
        ttk.Button(bf, text="Use this", command=self.ok).pack(side="right", padx=6)
        th = self.src.copy(); th.thumbnail((200, 200))
        self._orig_tk = ImageTk.PhotoImage(th)
        self.orig.configure(image=self._orig_tk)
        self.update_preview()
        self.grab_set()

    def render(self):
        w, h = self.size
        sw, sh = self.src.size
        aspect = w / h
        cw, ch = (sw, sw / aspect) if sw / sh < aspect else (sh * aspect, sh)
        z = max(1.0, self.v["zoom"].get())
        cw, ch = cw / z, ch / z
        cx = sw / 2 + self.v["x"].get() * (sw - cw) / 2
        cy = sh / 2 + self.v["y"].get() * (sh - ch) / 2
        box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
        im = self.src.resize((w, h), Image.LANCZOS, box=box)
        im = ImageEnhance.Brightness(im).enhance(self.v["bright"].get())
        im = ImageEnhance.Contrast(im).enhance(self.v["contrast"].get())
        if self.v["invert"].get():
            im = ImageOps.invert(im)
        return to_mask(im, self.v["method"].get(), int(self.v["thr"].get()))

    def update_preview(self):
        self.mask = self.render()
        scale = 3 if self.size[1] > 64 else 5
        self._tk = ImageTk.PhotoImage(mask_to_display(self.mask, scale))
        self.prev.configure(image=self._tk)

    def ok(self):
        self.result = self.mask
        self.destroy()


# --------------------------------------------------------------------------- main window
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Trellis Badge Setup")
        self.minsize(1000, 640)
        self.log_q = queue.Queue()
        self.busy = False
        self._loading = False
        self.cur = 0
        self.ws = None
        self.build_ui()
        self.open_workspace(DEFAULT_WS, create=True)
        self.after(100, self.poll_log)
        self.refresh_ports()
        self.last_seen, self.pending = {}, {}     # badge id -> time seen / port waiting to load
        self.auto_load = True
        self.after(500, self.watch_badges)

    # ---------------------------------------------------------------- workspace
    def open_workspace(self, path, create=False):
        path = Path(path)
        cfg_path = path / "config.json"
        if not cfg_path.exists():
            if not create:
                messagebox.showerror("Open", "No config.json in %s" % path)
                return
            (path / "img").mkdir(parents=True, exist_ok=True)
            for f in library_icons():                         # bundled lab icons to choose from
                shutil.copy(f, path / "img" / f.name)
            cfg_path.write_text(json.dumps(TEMPLATE, indent=2))
        (path / "img").mkdir(exist_ok=True)
        self.ws = path
        self.cfg = json.loads(cfg_path.read_text())
        for k, v in TEMPLATE.items():
            self.cfg.setdefault(k, json.loads(json.dumps(v)))   # copy: never edit TEMPLATE itself
        if not self.cfg["badges"]:
            self.cfg["badges"] = [dict(TEMPLATE["badges"][0])]
        st = self.cfg.pop("_setup", {})
        self.wear = st.get("wear", 0) % len(self.cfg["badges"])
        self.status_choice.set(st.get("status", "(no status)"))
        self.cur = 0
        self.ws_label.configure(text="Badge set: %s" % path)
        self.load_settings_fields()
        self.refresh_badge_list()
        self.refresh_status_list()
        self.refresh_tpl_list()
        self.select_badge(self.wear)

    def save(self, quiet=False):
        if not self.apply_settings(show_errors=not quiet):
            return False
        data = dict(self.cfg)
        data["_setup"] = {"wear": self.wear, "status": self.status_choice.get()}
        (self.ws / "config.json").write_text(json.dumps(data, indent=2))
        if not quiet:
            self.log("Saved %s" % (self.ws / "config.json"))
        return True

    def device_config(self):
        """config.json as the badge gets it (no editor-only keys)."""
        return {k: v for k, v in self.cfg.items() if not k.startswith("_")}

    def images(self, max_h=None, min_h=None):
        out = []
        for f in sorted((self.ws / "img").glob("*.bit")):
            s = bit_size(f)
            if s and (max_h is None or s[1] <= max_h) and (min_h is None or s[1] >= min_h):
                out.append(f.name)
        return out

    def import_image(self, size, kind, suffix):
        p = filedialog.askopenfilename(title="Choose a picture", filetypes=[
            ("Pictures", "*.png *.jpg *.jpeg *.gif *.bmp *.webp *.tif *.tiff"), ("All files", "*.*")])
        if not p:
            return None
        try:
            dlg = ImageDialog(self, p, size, kind)
        except Exception as e:
            messagebox.showerror("Import", "Can't open that picture:\n%s" % e)
            return None
        self.wait_window(dlg)
        if dlg.result is None:
            return None
        base = slug(Path(p).stem) + suffix
        name = base + ".bit"
        i = 2
        while (self.ws / "img" / name).exists():
            name = "%s-%d.bit" % (base, i); i += 1
        br.save_bit(dlg.result, self.ws / "img" / name)
        return name

    # ---------------------------------------------------------------- UI
    def build_ui(self):
        menubar = tk.Menu(self)
        fm = tk.Menu(menubar, tearoff=False)
        fm.add_command(label="Open badge set folder...", command=self.menu_open)
        fm.add_command(label="New badge set folder...", command=self.menu_new)
        fm.add_command(label="Save", accelerator="Ctrl+S", command=self.save)
        fm.add_separator()
        fm.add_command(label="Quit", command=self.destroy)
        menubar.add_cascade(label="File", menu=fm)
        self.config(menu=menubar)
        self.bind_all("<Control-s>", lambda e: self.save())

        root = ttk.Frame(self, padding=8)
        root.pack(fill="both", expand=True)
        root.columnconfigure(0, weight=1); root.columnconfigure(1, weight=0); root.rowconfigure(1, weight=1)
        self.ws_label = ttk.Label(root, foreground="#555")
        self.ws_label.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))

        nb = ttk.Notebook(root)
        nb.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        self.build_badges_tab(nb)
        self.build_status_tab(nb)
        self.build_settings_tab(nb)

        right = ttk.Frame(root)
        right.grid(row=1, column=1, sticky="n")
        ttk.Label(right, text="Preview (what the badge shows when unplugged)",
                  font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.preview = tk.Label(right, bd=0, bg="#444", padx=10, pady=10)
        self.preview.pack(pady=(4, 4))
        sf = ttk.Frame(right)
        sf.pack(fill="x")
        ttk.Label(sf, text="Status shown on the badge:").pack(side="left")
        self.status_choice = tk.StringVar(value="(no status)")
        self.status_combo = ttk.Combobox(sf, textvariable=self.status_choice, state="readonly", width=40)
        self.status_combo.pack(side="left", padx=6)
        self.status_combo.bind("<<ComboboxSelected>>", lambda e: self.update_preview())
        self.warn = ttk.Label(right, foreground="#b00", wraplength=600, justify="left")
        self.warn.pack(anchor="w", pady=(4, 8))
        self.build_device_panel(right)

    def build_badges_tab(self, nb):
        t = ttk.Frame(nb, padding=8)
        nb.add(t, text="Nametags")
        t.columnconfigure(1, weight=1)
        lf = ttk.Frame(t)
        lf.grid(row=0, column=0, sticky="ns", padx=(0, 10))
        self.badge_list = tk.Listbox(lf, height=12, width=28, exportselection=False)
        self.badge_list.pack(fill="y", expand=True)
        self.badge_list.bind("<<ListboxSelect>>", lambda e: self.on_badge_select())
        bf = ttk.Frame(lf); bf.pack(fill="x", pady=4)
        for txt, cmd in [("Add", self.badge_add), ("Copy", self.badge_copy), ("Delete", self.badge_delete),
                         ("Up", lambda: self.badge_move(-1)), ("Down", lambda: self.badge_move(1))]:
            ttk.Button(bf, text=txt, width=6, command=cmd).pack(side="left", padx=1)
        ttk.Button(lf, text="Wear this nametag", command=self.badge_wear).pack(fill="x")
        ttk.Label(lf, text="* = the one worn. The others can be picked\non the badge in the Nametag app.",
                  foreground="#666").pack(anchor="w", pady=4)

        ed = ttk.Frame(t)
        ed.grid(row=0, column=1, sticky="nsew")
        ed.columnconfigure(1, weight=1)
        self.f = {k: tk.StringVar() for k in ("company", "name", "line1", "line2", "band", "icon",
                                               "fi0", "fi1", "fi2", "fi3")}
        r = 0
        ttk.Label(ed, text="Header (lab, group, project)").grid(row=r, column=0, sticky="w")
        ttk.Entry(ed, textvariable=self.f["company"]).grid(row=r, column=1, columnspan=2, sticky="we", pady=2); r += 1
        ttk.Label(ed, text="Name").grid(row=r, column=0, sticky="w")
        ttk.Entry(ed, textvariable=self.f["name"]).grid(row=r, column=1, columnspan=2, sticky="we", pady=2); r += 1

        ttk.Label(ed, text="Icon (44 x 44)").grid(row=r, column=0, sticky="w")
        self.icon_combo = ttk.Combobox(ed, textvariable=self.f["icon"], state="readonly")
        self.icon_combo.grid(row=r, column=1, sticky="we", pady=2)
        ttk.Button(ed, text="Import...", command=self.import_icon).grid(row=r, column=2, padx=4); r += 1

        ttk.Label(ed, text="Photo (104 x 128)").grid(row=r, column=0, sticky="w")
        pf = ttk.Frame(ed); pf.grid(row=r, column=1, columnspan=2, sticky="we", pady=2)
        self.photo_label = ttk.Label(pf, text="(none)", width=30)
        self.photo_label.pack(side="left")
        ttk.Button(pf, text="Import photo...", command=self.import_photo).pack(side="left", padx=4)
        ttk.Button(pf, text="Remove", command=self.remove_photo).pack(side="left"); r += 1

        ttk.Separator(ed).grid(row=r, column=0, columnspan=3, sticky="we", pady=8); r += 1
        ttk.Label(ed, text="Bottom band").grid(row=r, column=0, sticky="w")
        bb = ttk.Frame(ed); bb.grid(row=r, column=1, columnspan=2, sticky="w"); r += 1
        for val, txt in [("lines", "Two lines of text"), ("icons", "Row of small icons"), ("none", "Nothing")]:
            ttk.Radiobutton(bb, text=txt, value=val, variable=self.f["band"],
                            command=self.on_field_change).pack(side="left", padx=(0, 10))
        ttk.Label(ed, text="Line 1").grid(row=r, column=0, sticky="w")
        self.line1 = ttk.Entry(ed, textvariable=self.f["line1"])
        self.line1.grid(row=r, column=1, columnspan=2, sticky="we", pady=2); r += 1
        ttk.Label(ed, text="Line 2").grid(row=r, column=0, sticky="w")
        self.line2 = ttk.Entry(ed, textvariable=self.f["line2"])
        self.line2.grid(row=r, column=1, columnspan=2, sticky="we", pady=2); r += 1
        ttk.Label(ed, text="Small icons (32 x 32)").grid(row=r, column=0, sticky="nw")
        fi = ttk.Frame(ed); fi.grid(row=r, column=1, columnspan=2, sticky="we"); r += 1
        self.fi_combos = []
        for i in range(4):
            c = ttk.Combobox(fi, textvariable=self.f["fi%d" % i], state="readonly", width=22)
            c.grid(row=i // 2, column=i % 2, padx=(0, 6), pady=2, sticky="w")
            self.fi_combos.append(c)
        ttk.Button(fi, text="Import small icon...", command=self.import_small_icon).grid(row=2, column=0, sticky="w", pady=2)
        ttk.Label(ed, text="Tip: the status you pick on the right replaces the bottom band.",
                  foreground="#666").grid(row=r, column=0, columnspan=3, sticky="w", pady=(10, 0))
        for k, v in self.f.items():
            v.trace_add("write", lambda *a: self.on_field_change())

    def build_status_tab(self, nb):
        t = ttk.Frame(nb, padding=8)
        nb.add(t, text="Status messages")
        t.columnconfigure(0, weight=1)
        ttk.Label(t, text="Messages you can pick on the badge (Status app). They appear in a black band on "
                          "your nametag and stay there when unplugged.", wraplength=520).grid(row=0, column=0, columnspan=2, sticky="w")
        self.status_list = tk.Listbox(t, height=12, exportselection=False)
        self.status_list.grid(row=1, column=0, sticky="nsew", pady=6)
        self.status_list.bind("<<ListboxSelect>>", lambda e: self.on_status_select())
        bf = ttk.Frame(t); bf.grid(row=1, column=1, sticky="n", padx=6, pady=6)
        for txt, cmd in [("Up", lambda: self.status_move(-1)), ("Down", lambda: self.status_move(1)),
                         ("Delete", self.status_delete)]:
            ttk.Button(bf, text=txt, width=8, command=cmd).pack(pady=1)
        self.status_entry = tk.StringVar()
        self.status_entry.trace_add("write", lambda *a: self.check_status_entry())
        ef = ttk.Frame(t); ef.grid(row=2, column=0, columnspan=2, sticky="we")
        ef.columnconfigure(0, weight=1)
        ttk.Entry(ef, textvariable=self.status_entry).grid(row=0, column=0, sticky="we")
        ttk.Button(ef, text="Add", command=self.status_add).grid(row=0, column=1, padx=4)
        ttk.Button(ef, text="Replace selected", command=self.status_replace).grid(row=0, column=2)
        self.status_fit = ttk.Label(t, foreground="#666")
        self.status_fit.grid(row=3, column=0, columnspan=2, sticky="w", pady=4)

        tf = ttk.LabelFrame(t, text="Fill-in templates (completed on the badge with the buttons)", padding=6)
        tf.grid(row=4, column=0, columnspan=2, sticky="nsew", pady=(8, 0))
        tf.columnconfigure(0, weight=1)
        ttk.Label(tf, text="Use {min} for a number of minutes or {time} for a clock time, e.g. "
                           "\"Gel running until {time}\". On the badge: Status app, pick the template, "
                           "L adds time, R puts it on your nametag.", wraplength=520, foreground="#555"
                  ).grid(row=0, column=0, columnspan=2, sticky="w")
        self.tpl_list = tk.Listbox(tf, height=6, exportselection=False)
        self.tpl_list.grid(row=1, column=0, sticky="nsew", pady=4)
        self.tpl_list.bind("<<ListboxSelect>>", lambda e: self.on_tpl_select())
        tb = ttk.Frame(tf); tb.grid(row=1, column=1, sticky="n", padx=6, pady=4)
        ttk.Button(tb, text="Delete", width=8, command=self.tpl_delete).pack(pady=1)
        self.tpl_entry = tk.StringVar()
        self.tpl_entry.trace_add("write", lambda *a: self.check_tpl_entry())
        te = ttk.Frame(tf); te.grid(row=2, column=0, columnspan=2, sticky="we")
        te.columnconfigure(0, weight=1)
        ttk.Entry(te, textvariable=self.tpl_entry).grid(row=0, column=0, sticky="we")
        ttk.Button(te, text="Add", command=self.tpl_add).grid(row=0, column=1, padx=4)
        ttk.Button(te, text="Replace selected", command=self.tpl_replace).grid(row=0, column=2)
        self.tpl_fit = ttk.Label(tf, foreground="#666")
        self.tpl_fit.grid(row=3, column=0, columnspan=2, sticky="w", pady=2)

    def build_settings_tab(self, nb):
        t = ttk.Frame(nb, padding=8)
        nb.add(t, text="Timer & counter")
        t.columnconfigure(1, weight=1)
        self.s = {k: tk.StringVar() for k in ("presets", "ca", "cb", "idle", "alarm")}
        rows = [("Timer presets", "presets", "Bare numbers are minutes; also 30s, 1h. Example: 30s, 1, 5, 10, 90"),
                ("Counter left label", "ca", "e.g. Blue, Live, Male"),
                ("Counter right label", "cb", "e.g. White, Dead, Female"),
                ("Back to nametag after (s)", "idle", "seconds without a button press"),
                ("Alarm fast-flash (s)", "alarm", "then a slow blink until you press a button")]
        for i, (lbl, k, hint) in enumerate(rows):
            ttk.Label(t, text=lbl).grid(row=i * 2, column=0, sticky="w", pady=(6, 0))
            ttk.Entry(t, textvariable=self.s[k]).grid(row=i * 2, column=1, sticky="we", pady=(6, 0))
            ttk.Label(t, text=hint, foreground="#666").grid(row=i * 2 + 1, column=1, sticky="w")

    def build_device_panel(self, parent):
        box = ttk.LabelFrame(parent, text="Badge", padding=8)
        box.pack(fill="both", expand=True)
        pf = ttk.Frame(box); pf.pack(fill="x")
        ttk.Label(pf, text="Port").pack(side="left")
        self.port = tk.StringVar()
        self.port_combo = ttk.Combobox(pf, textvariable=self.port, width=10)
        self.port_combo.pack(side="left", padx=4)
        ttk.Button(pf, text="Find", command=self.refresh_ports).pack(side="left")
        self.port_info = ttk.Label(pf, foreground="#666")
        self.port_info.pack(side="left", padx=8)
        bf = ttk.Frame(box); bf.pack(fill="x", pady=6)
        self.btns = []
        for txt, cmd in [("Send to badge", self.do_upload), ("Load from badge", self.do_download),
                         ("Install / update firmware", self.do_install), ("Flash MicroPython (new board)", self.do_flash)]:
            b = ttk.Button(bf, text=txt, command=cmd)
            b.pack(side="left", padx=(0, 4))
            self.btns.append(b)
        self.logbox = tk.Text(box, height=9, width=80, state="disabled", font=("Consolas", 9))
        self.logbox.pack(fill="both", expand=True)

    # ---------------------------------------------------------------- badges
    def refresh_badge_list(self):
        self.badge_list.delete(0, "end")
        for i, b in enumerate(self.cfg["badges"]):
            self.badge_list.insert("end", "%s %s - %s" % ("*" if i == self.wear else "  ",
                                                         b.get("company", ""), b.get("name", "")))
        self.badge_list.selection_clear(0, "end")
        self.badge_list.selection_set(self.cur)
        icons = ["(none)"] + self.images(max_h=64, min_h=33)
        self.icon_combo.configure(values=icons)
        small = ["(none)"] + self.images(max_h=32)
        for c in self.fi_combos:
            c.configure(values=small)

    def select_badge(self, i):
        self.cur = max(0, min(i, len(self.cfg["badges"]) - 1))
        self.refresh_badge_list()
        self.load_badge_fields()

    def on_badge_select(self):
        s = self.badge_list.curselection()
        if s:
            self.cur = s[0]
            self.load_badge_fields()

    def load_badge_fields(self):
        b = self.cfg["badges"][self.cur]
        self._loading = True
        name_of = lambda p: os.path.basename(p) if p else "(none)"  # noqa: E731
        self.f["company"].set(b.get("company", ""))
        self.f["name"].set(b.get("name", ""))
        d = [x[0] if isinstance(x, list) else x for x in (b.get("details") or [])] + ["", ""]
        self.f["line1"].set(d[0]); self.f["line2"].set(d[1])
        fi = list(b.get("footer_icons") or []) + [None] * 4
        for i in range(4):
            self.f["fi%d" % i].set(name_of(fi[i]))
        self.f["band"].set("icons" if b.get("footer_icons") else ("lines" if b.get("details") else
                           ("lines" if "details" not in b and "footer_icons" not in b else "none")))
        self.f["icon"].set(name_of(b.get("icon")))
        self.photo_label.configure(text=name_of(b.get("image")))
        self._loading = False
        self.update_band_state()
        self.update_preview()

    def update_band_state(self):
        band = self.f["band"].get()
        state = "normal" if band == "lines" else "disabled"
        self.line1.configure(state=state); self.line2.configure(state=state)
        for c in self.fi_combos:
            c.configure(state="readonly" if band == "icons" else "disabled")

    def on_field_change(self):
        if self._loading or not self.ws:
            return
        b = self.cfg["badges"][self.cur]
        b["company"] = self.f["company"].get()
        b["name"] = self.f["name"].get()
        ic = self.f["icon"].get()
        if ic and ic != "(none)":
            b["icon"] = "/img/" + ic
        else:
            b.pop("icon", None)
        band = self.f["band"].get()
        b.pop("details", None); b.pop("footer_icons", None)
        if band == "lines":
            lines = [self.f["line1"].get(), self.f["line2"].get()]
            while lines and not lines[-1]:
                lines.pop()
            b["details"] = lines
        elif band == "icons":
            b["footer_icons"] = ["/img/" + self.f["fi%d" % i].get() for i in range(4)
                                 if self.f["fi%d" % i].get() not in ("", "(none)")]
        self.update_band_state()
        sel = self.cur
        self.badge_list.delete(sel)
        self.badge_list.insert(sel, "%s %s - %s" % ("*" if sel == self.wear else "  ", b["company"], b["name"]))
        self.badge_list.selection_set(sel)
        self.update_preview()

    def badge_add(self):
        self.cfg["badges"].append({"company": "Your Lab", "name": "Your Name", "details": ["", ""]})
        self.select_badge(len(self.cfg["badges"]) - 1)

    def badge_copy(self):
        self.cfg["badges"].insert(self.cur + 1, json.loads(json.dumps(self.cfg["badges"][self.cur])))
        self.select_badge(self.cur + 1)

    def badge_delete(self):
        if len(self.cfg["badges"]) == 1:
            messagebox.showinfo("Delete", "You need at least one nametag.")
            return
        del self.cfg["badges"][self.cur]
        if self.wear >= len(self.cfg["badges"]) or self.wear == self.cur:
            self.wear = 0
        elif self.wear > self.cur:
            self.wear -= 1
        self.select_badge(self.cur)

    def badge_move(self, d):
        i, j = self.cur, self.cur + d
        bs = self.cfg["badges"]
        if 0 <= j < len(bs):
            bs[i], bs[j] = bs[j], bs[i]
            if self.wear in (i, j):
                self.wear = j if self.wear == i else i
            self.select_badge(j)

    def badge_wear(self):
        self.wear = self.cur
        self.refresh_badge_list()

    def import_icon(self):
        n = self.import_image(ICON_SIZE, "icon", "-icon")
        if n:
            self.refresh_badge_list(); self.f["icon"].set(n)

    def import_small_icon(self):
        n = self.import_image(SMALL_ICON, "icon", "-32")
        if n:
            self.refresh_badge_list()
            for i in range(4):
                if self.f["fi%d" % i].get() in ("", "(none)"):
                    self.f["fi%d" % i].set(n); break
            self.f["band"].set("icons")

    def import_photo(self):
        n = self.import_image(PHOTO_SIZE, "photo", "-photo")
        if n:
            self.cfg["badges"][self.cur]["image"] = "/img/" + n
            self.photo_label.configure(text=n)
            self.update_preview()

    def remove_photo(self):
        self.cfg["badges"][self.cur].pop("image", None)
        self.photo_label.configure(text="(none)")
        self.update_preview()

    # ---------------------------------------------------------------- statuses
    def refresh_status_list(self):
        self.status_list.delete(0, "end")
        for s in self.cfg["statuses"]:
            self.status_list.insert("end", s)
        vals = ["(no status)"] + self.cfg["statuses"]
        self.status_combo.configure(values=vals)
        if self.status_choice.get() not in vals:
            self.status_choice.set("(no status)")
        self.update_preview()

    def on_status_select(self):
        s = self.status_list.curselection()
        if s:
            self.status_entry.set(self.cfg["statuses"][s[0]])

    def check_status_entry(self):
        s = self.status_entry.get().strip()
        if not s or not use_fonts():
            self.status_fit.configure(text="", foreground="#666")
        elif br.status_fits(s):
            self.status_fit.configure(text="Fits on the nametag.", foreground="#080")
        else:
            self.status_fit.configure(text="Too long: only about 2 short lines fit. Shorten it.", foreground="#b00")

    def status_add(self):
        s = self.status_entry.get().strip()
        if s:
            self.cfg["statuses"].append(s)
            self.status_entry.set("")
            self.refresh_status_list()

    def status_replace(self):
        sel = self.status_list.curselection()
        s = self.status_entry.get().strip()
        if sel and s:
            old = self.cfg["statuses"][sel[0]]
            self.cfg["statuses"][sel[0]] = s
            if self.status_choice.get() == old:
                self.status_choice.set(s)
            self.refresh_status_list()

    def status_delete(self):
        sel = self.status_list.curselection()
        if sel:
            del self.cfg["statuses"][sel[0]]
            self.refresh_status_list()

    # fill-in templates ------------------------------------------------------------
    @staticmethod
    def tpl_widest(t):
        """Template filled with its widest possible values, for the fit check."""
        return t.replace("{min}", "240").replace("{time}", "20:45")

    def refresh_tpl_list(self):
        self.tpl_list.delete(0, "end")
        for t in self.cfg["status_templates"]:
            self.tpl_list.insert("end", t)

    def on_tpl_select(self):
        s = self.tpl_list.curselection()
        if s:
            self.tpl_entry.set(self.cfg["status_templates"][s[0]])

    def check_tpl_entry(self):
        t = self.tpl_entry.get().strip()
        if not t:
            self.tpl_fit.configure(text="", foreground="#666")
        elif not use_fonts():
            self.tpl_fit.configure(text="", foreground="#666")
        elif "{min}" not in t and "{time}" not in t:
            self.tpl_fit.configure(text="Add {min} or {time} - otherwise use a normal status above.",
                                   foreground="#b00")
        elif br.status_fits(self.tpl_widest(t)):
            self.tpl_fit.configure(text="Fits, e.g. \"%s\"" % self.tpl_widest(t), foreground="#080")
        else:
            self.tpl_fit.configure(text="Too long once filled in (\"%s\"). Shorten it." % self.tpl_widest(t),
                                   foreground="#b00")

    def tpl_ok(self, t):
        return t and ("{min}" in t or "{time}" in t)

    def tpl_add(self):
        t = self.tpl_entry.get().strip()
        if self.tpl_ok(t):
            self.cfg["status_templates"].append(t)
            self.tpl_entry.set("")
            self.refresh_tpl_list()

    def tpl_replace(self):
        sel = self.tpl_list.curselection()
        t = self.tpl_entry.get().strip()
        if sel and self.tpl_ok(t):
            self.cfg["status_templates"][sel[0]] = t
            self.refresh_tpl_list()

    def tpl_delete(self):
        sel = self.tpl_list.curselection()
        if sel:
            del self.cfg["status_templates"][sel[0]]
            self.refresh_tpl_list()

    def status_move(self, d):
        sel = self.status_list.curselection()
        if sel:
            i, j = sel[0], sel[0] + d
            st = self.cfg["statuses"]
            if 0 <= j < len(st):
                st[i], st[j] = st[j], st[i]
                self.refresh_status_list()
                self.status_list.selection_set(j)

    # ---------------------------------------------------------------- settings
    def load_settings_fields(self):
        c = self.cfg
        self.s["presets"].set(fmt_presets(c["timer_presets"]))
        labels = (c.get("counter_labels") or ["A", "B"]) + ["", ""]
        self.s["ca"].set(labels[0]); self.s["cb"].set(labels[1])
        self.s["idle"].set(str(c["idle_home_s"])); self.s["alarm"].set(str(c["alarm_flash_s"]))

    def apply_settings(self, show_errors=True):
        try:
            self.cfg["timer_presets"] = parse_presets(self.s["presets"].get())
            self.cfg["counter_labels"] = [self.s["ca"].get().strip() or "A", self.s["cb"].get().strip() or "B"]
            self.cfg["idle_home_s"] = max(10, int(self.s["idle"].get()))
            self.cfg["alarm_flash_s"] = max(0, int(self.s["alarm"].get()))
            return True
        except ValueError as e:
            if show_errors:
                messagebox.showerror("Timer & counter", str(e))
            return False

    # ---------------------------------------------------------------- preview
    def current_status(self):
        s = self.status_choice.get()
        return "" if s == "(no status)" else s

    def update_preview(self):
        if not self.ws:
            return
        if not use_fonts():
            self._prev_tk = None
            self.preview.configure(image="", width=74, height=17, fg="#eee", font=("Segoe UI", 12),
                                   text="Plug in your badge to see the preview here.\n"
                                        "(The preview uses the badge's own fonts, which\n"
                                        "are copied from the badge the first time.)")
            self.warn.configure(text="")
            return
        b = self.cfg["badges"][self.cur]
        im, warns = br.draw_badge(b, self.current_status(), str(self.ws))
        self._prev_tk = ImageTk.PhotoImage(screen_to_display(im, 2))
        self.preview.configure(image=self._prev_tk, text="", width=0, height=0)
        self.warn.configure(text="\n".join("! " + w for w in warns))

    # ---------------------------------------------------------------- device
    def refresh_ports(self):
        ports = find_badge_ports()
        self.port_combo.configure(values=ports)
        if ports and self.port.get() not in ports:
            self.port.set(ports[0])
        drive = find_bootsel_drive()
        if ports:
            self.port_info.configure(text="badge found on %s" % ", ".join(ports))
        elif drive:
            self.port_info.configure(text="board in BOOTSEL mode (%s): use Flash MicroPython" % drive)
        else:
            self.port_info.configure(text="no badge found - plug it in (it loads automatically)")

    def log(self, msg):
        self.log_q.put(msg)

    def poll_log(self):
        while not self.log_q.empty():
            m = self.log_q.get()
            if m is None:
                self.set_busy(False); continue
            if callable(m):              # work handed back to the UI thread
                m(); continue
            self.logbox.configure(state="normal")
            self.logbox.insert("end", m.rstrip() + "\n")
            self.logbox.see("end")
            self.logbox.configure(state="disabled")
        self.after(100, self.poll_log)

    def set_busy(self, busy):
        self.busy = busy
        for b in self.btns:
            b.configure(state="disabled" if busy else "normal")
        if not busy:
            self.refresh_ports()

    def run_bg(self, fn):
        if self.busy:
            return
        # snapshot UI values: the worker thread must not touch tk variables
        self._port = self.port.get().strip() or "auto"
        self._status = self.current_status()
        self._wear = self.wear
        self.set_busy(True)

        def wrap():
            try:
                fn()
            except Exception as e:
                self.log("ERROR: %s" % e)
            finally:
                self.log_q.put(None)
        threading.Thread(target=wrap, daemon=True).start()

    def mp(self, *args, check=True):
        cmd = [sys.executable, "-m", "mpremote", "connect", self._port] + list(args)
        for attempt in range(10):          # the port vanishes for a few seconds after a reset
            p = subprocess.run(cmd, capture_output=True, text=True,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            out = (p.stdout + p.stderr).strip()
            if p.returncode == 0 or "failed to access" not in out and "no device found" not in out:
                break
            time.sleep(1.5)
        if check and p.returncode != 0:
            raise RuntimeError(out or "mpremote failed (is the badge plugged in? is Thonny open?)")
        return out

    def need_port(self):
        if not find_badge_ports() and not self.port.get():
            messagebox.showwarning("Badge", "No badge found. Plug it in (USB) and press Find.")
            return False
        return True

    def referenced_images(self):
        refs = set()
        for b in self.cfg["badges"]:
            for p in [b.get("image"), b.get("icon")] + list(b.get("footer_icons") or []):
                if p:
                    refs.add(os.path.basename(p))
        return sorted(refs)

    def upload_steps(self):
        has_fw = "yes" in self.mp("exec", "import os\nprint('yes' if 'main.py' in os.listdir('/') else 'no')")
        if not has_fw:
            self.log("This badge has no Trellis firmware yet - installing it first.")
            self.install_steps()
        tmp = Path(tempfile.mkdtemp())
        (tmp / "config.json").write_text(json.dumps(self.device_config(), indent=1))
        missing = [n for n in self.referenced_images() if not (self.ws / "img" / n).exists()]
        if missing:
            raise RuntimeError("missing image files: %s" % ", ".join(missing))
        args = ["exec", "import os\ntry: os.mkdir('/img')\nexcept OSError: pass",
                "+", "cp", str(tmp / "config.json"), ":config.json"]
        for n in self.referenced_images():
            args += ["+", "cp", str(self.ws / "img" / n), ":img/" + n]
        self.log("Copying config.json and %d pictures..." % len(self.referenced_images()))
        self.mp(*args)
        # delete pictures the new config doesn't use (e.g. a previous owner's photo)
        keep = repr(self.referenced_images())
        out = self.mp("exec", "import os\nkeep=%s\nfor f in os.listdir('/img'):\n if f not in keep:\n"
                              "  os.remove('/img/'+f); print('removed', f)" % keep)
        if out:
            self.log(out)
        st = self._status
        si = self.cfg["statuses"].index(st) + 1 if st in self.cfg["statuses"] else 0
        code = ("import json\ntry: s=json.load(open('/state.json'))\nexcept Exception: s={}\n"
                "s['badge']=%d\ns['status']=%d\njson.dump(s,open('/state.json','w'))" % (self._wear, si))
        self.mp("exec", code)
        # give the badge the time: main.py sets its clock from /clock.json on the next boot and
        # deletes the file, so {time} status templates start near "now"
        import datetime
        n = datetime.datetime.now() + datetime.timedelta(seconds=3)       # ~reset time
        self.mp("exec", "open('/clock.json','w').write('%s')"
                % json.dumps([n.year, n.month, n.day, n.weekday(), n.hour, n.minute, n.second]))
        self.mp("reset")
        self.log("Done! The badge restarts and shows your nametag (about 3 s).")

    def install_steps(self):
        if not (HERE / "tools" / "deploy.py").exists():
            raise RuntimeError("Installing firmware needs the full Trellis Badge folder (with device/ and "
                               "tools/). Badges that already run it only need Send to badge.")
        self.log("Installing Trellis Badge firmware...")
        p = subprocess.run([sys.executable, str(HERE / "tools" / "deploy.py"), self._port], capture_output=True,
                           text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if p.returncode != 0:
            raise RuntimeError((p.stdout + p.stderr).strip()[-600:])
        self.log("Firmware installed.")

    def do_upload(self):
        if not self.need_port() or not self.save(quiet=True):
            return
        self.log("--- Sending to badge (%s)" % (self.port.get() or "auto"))
        self.run_bg(self.with_remember(self.upload_steps))

    def do_install(self):
        if not self.need_port() or not self.save(quiet=True):
            return
        if not messagebox.askyesno("Install firmware", "Copy the Trellis Badge firmware onto the badge, "
                                   "then send your nametags?\n(Counter values on the badge are kept.)"):
            return
        self.run_bg(self.with_remember(lambda: (self.install_steps(), self.upload_steps())))

    def with_remember(self, fn):
        """After a successful send, this folder is the badge's folder (found again when it's plugged in)."""
        ports = find_badge_ports()
        bid = badge_id_for(self.port.get().strip() or (ports[0] if ports else ""))
        ws = self.ws

        def run():
            fn()
            if bid:
                remember_badge(bid, ws)
                self.last_seen[bid] = time.time() + 30      # don't reload it while it restarts
        return run

    # ---------------------------------------------------------------- loading what's on a badge
    def watch_badges(self):
        """Every 2 s: a badge that wasn't connected a moment ago gets loaded automatically."""
        try:
            t = time.time()
            for port, bid in find_badges():
                if t - self.last_seen.get(bid, -1e9) > 10:   # absent for >10 s (resets take ~3 s)
                    self.pending[bid] = port
                self.last_seen[bid] = max(self.last_seen.get(bid, 0), t)
            self.pending = {b: p for b, p in self.pending.items() if self.last_seen[b] >= t}
            if self.pending and not self.busy and self.auto_load and not self.dialog_open():
                bid, port = self.pending.popitem()
                self.load_badge(port, bid, ask=False)
        finally:
            self.after(2000, self.watch_badges)

    def do_download(self):
        if not self.need_port():
            return
        port = self.port.get().strip() or find_badge_ports()[0]
        self.load_badge(port, badge_id_for(port) or port, ask=True)

    def load_badge(self, port, bid, ask):
        """Copy the badge's config, status and pictures into its own folder and open it."""
        self.port.set(port)
        self.save(quiet=True)                      # keep any edits in the folder that's open now
        self.log("--- Badge plugged in (%s) - loading what's on it" % port)

        def steps():
            self.import_badge_files()
            tmp = Path(tempfile.mkdtemp())
            (tmp / "img").mkdir()
            try:
                self.mp("cp", ":config.json", str(tmp / "config.json"))
                cfg = json.loads((tmp / "config.json").read_text())
            except Exception:
                cfg = None
            if not cfg or not cfg.get("badges"):
                self.log("This badge has no nametags yet. Set them up here and press Send to badge.")
                return
            try:
                self.mp("cp", ":state.json", str(tmp / "state.json"))
                state = json.loads((tmp / "state.json").read_text())
            except Exception:
                state = {}
            refs = sorted({p for b in cfg["badges"]
                           for p in [b.get("image"), b.get("icon")] + list(b.get("footer_icons") or []) if p})
            args = []
            for p in refs:
                args += ["+", "cp", ":" + p.lstrip("/"), str(tmp / "img" / os.path.basename(p))]
            if args:
                self.log("Copying %d pictures from the badge..." % len(refs))
                self.mp(*args[1:], check=False)            # a missing picture shouldn't stop the load
            si = state.get("status", 0)
            sts = cfg.get("statuses", [])
            cfg["_setup"] = {"wear": state.get("badge", 0),
                             "status": sts[si - 1] if 0 < si <= len(sts) else "(no status)"}
            (tmp / "config.json").write_text(json.dumps(cfg, indent=2))
            self.log_q.put(lambda: self.adopt_badge_set(tmp, bid, ask))
        self.run_bg(steps)

    def import_badge_files(self):
        """Worker thread: on a computer without the firmware folder, copy the fonts (for the preview)
        and the icon library from the badge. Done once; later badges only add what's missing."""
        if (DEVICE / "fonts" / "s14.fnt").exists() and list(DEVICE.glob("img/icon-*.bit")):
            return                                            # full firmware folder: nothing needed
        out = self.mp("exec", "import os\nfor d in ('fonts','icons','img'):\n try: print(d+':'+' '.join("
                              "os.listdir(d)))\n except OSError: pass", check=False)
        have = {}
        for line in out.splitlines():
            if ":" in line:
                d, names = line.split(":", 1)
                have[d.strip()] = names.split()
        icons = have.get("icons") or [n for n in have.get("img", []) if n.startswith("icon-")]
        icon_dir = "icons" if have.get("icons") else "img"
        want = [("fonts", n, "fonts") for n in have.get("fonts", []) if n.endswith(".fnt")]
        want += [(icon_dir, n, "icons") for n in icons if n.endswith(".bit")]
        base = from_badge_dir()
        args = []
        for src, n, dst in want:
            (base / dst).mkdir(parents=True, exist_ok=True)
            if not (base / dst / n).exists():
                args += ["+", "cp", ":%s/%s" % (src, n), str(base / dst / n)]
        if args:
            self.log("First time on this computer: copying fonts and icons from the badge...")
            self.mp(*args[1:], check=False)
            self.log_q.put(self.after_badge_files)

    def after_badge_files(self):
        """UI thread: fonts/icons just arrived - give the open set the icons and redraw the preview."""
        for f in library_icons():
            if not (self.ws / "img" / f.name).exists():
                shutil.copy(f, self.ws / "img" / f.name)
        self.select_badge(self.cur)                           # refreshes icon lists + preview
        self.check_status_entry(); self.check_tpl_entry()

    def adopt_badge_set(self, tmp, bid, ask):
        """UI thread: put a downloaded set in the badge's folder (asking if that would lose edits)."""
        cfg = json.loads((tmp / "config.json").read_text())
        folder = badge_map().get(bid)
        if folder:
            folder = Path(folder)
            if set_signature(folder) != set_signature(tmp):
                if not messagebox.askyesno(
                        "Badge plugged in",
                        "The nametags on this badge differ from your copy in\n%s\n\n"
                        "Yes: load what's on the badge (replaces that copy)\n"
                        "No: keep your copy (press Send to badge to put it on the badge)" % folder):
                    self.open_workspace(folder)
                    self.log("Opened your copy for this badge (not sent yet): %s" % folder)
                    return
            elif ask and not messagebox.askyesno("Load from badge", "Reload this badge into\n%s?" % folder):
                return
        else:
            name = cfg["badges"][0].get("name") or "Badge"
            folder = badges_root() / (re.sub(r'[<>:"/\\|?*]+', "", name).strip() or "Badge")
            if folder.exists():
                folder = folder.with_name("%s - %s" % (folder.name, bid[-4:]))
        (folder / "img").mkdir(parents=True, exist_ok=True)
        for f in library_icons():                               # bundled icons to pick from
            if not (folder / "img" / f.name).exists():
                shutil.copy(f, folder / "img" / f.name)
        for f in (tmp / "img").glob("*.bit"):
            shutil.copy(f, folder / "img" / f.name)
        shutil.copy(tmp / "config.json", folder / "config.json")
        shutil.rmtree(tmp, ignore_errors=True)
        remember_badge(bid, folder)
        self.open_workspace(folder)
        self.log("Loaded %d nametags from the badge. Edits are saved in %s" % (len(cfg["badges"]), folder))

    def dialog_open(self):
        """True while a dialog is open (don't start a load in the middle of e.g. a photo import)."""
        try:
            w = self.grab_current()
            return w is not None and w is not self
        except Exception:
            return False


    def do_flash(self):
        drive = find_bootsel_drive()
        uf2 = sorted(UF2_DIR.glob("*.uf2"))
        if not uf2:
            messagebox.showerror("Flash", "No MicroPython .uf2 in %s" % UF2_DIR)
            return
        if not drive:
            messagebox.showinfo("Flash MicroPython",
                                "Put the board in BOOTSEL mode first:\n\n1. Unplug it.\n2. Hold the BOOT button "
                                "(on the back).\n3. Plug it in, then let go.\n\nA drive called RPI-RP2 appears. "
                                "Then press this button again.")
            return

        def steps():
            self.log("Copying %s to %s ..." % (uf2[-1].name, drive))
            shutil.copy(uf2[-1], os.path.join(drive, uf2[-1].name))
            self.log("MicroPython flashed. The board restarts; press Find, then 'Install / update firmware'.")
        self.run_bg(steps)

    # ---------------------------------------------------------------- menu
    def menu_open(self):
        d = filedialog.askdirectory(title="Open badge set folder (contains config.json)")
        if d:
            self.open_workspace(d)

    def menu_new(self):
        d = filedialog.askdirectory(title="Choose an empty folder for the new badge set")
        if d:
            if (Path(d) / "config.json").exists():
                messagebox.showerror("New", "That folder already has a config.json. Use Open instead.")
                return
            self.open_workspace(d, create=True)


if __name__ == "__main__":
    App().mainloop()
