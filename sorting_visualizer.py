"""Sorting Algorithm Visualizer

A Tkinter desktop app that animates Bubble, Quick, Insertion and
Selection Sort. Each algorithm is a generator that yields after every
comparison/swap, so the UI can redraw without freezing.
"""

import tkinter as tk
import tkinter.font as tkfont
import random
import re

# ==========================================
# COLORS AND SETTINGS
# ==========================================

BG = "#0A0F1E"          # window background
SIDEBAR = "#0F1629"     # left sidebar
PANEL = "#141C33"       # main panels
CARD = "#1A2342"        # cards / unselected items
SECOND = "#2A3459"      # secondary buttons
INPUT_BG = "#0B1122"
BORDER = "#2A3558"

ACCENT = "#7C5CFF"      # violet (main accent)
CYAN = "#22D3EE"
GREEN = "#34D399"
RED = "#FB7185"
ROSE = "#F43F5E"
YELLOW = "#FBBF24"
BLUE = "#3B82F6"
BAR = "#5B8CFF"         # normal bar color

WHITE = "#EEF2FF"
GREY = "#9AA7C7"
MUTED = "#66749A"

DISABLED_BG = "#1B2340"
DISABLED_FG = "#56628A"

MIN_VALUE = 1
MAX_VALUE = 999
MAX_ITEMS = 25

BASE_W, BASE_H = 1200, 800
SIDEBAR_W = 310

ALGORITHMS = {
    "bubble": "BUBBLE SORT",
    "quick": "QUICK SORT",
    "insertion": "INSERTION SORT",
    "selection": "SELECTION SORT",
}

# ==========================================
# MAIN WINDOW
# ==========================================

root = tk.Tk()
root.title("Sorting Visualizer")
root.geometry(f"{BASE_W}x{BASE_H}")
root.minsize(900, 720)
root.configure(bg=BG)
root.resizable(True, True)

numbers = []
original_numbers = []
sorted_indices = set()

comparisons = 0
swaps = 0
passes = 0

running = False
paused = False
step_mode = False

sort_generator = None
after_id = None

order_var = tk.StringVar(value="asc")
is_maximized = False
active_algorithm = "bubble"

# ==========================================
# AUTO-SCALING FONTS
# ==========================================

scalable_fonts = []
ROUND_BUTTONS = []
ui_scale = 1.0
resize_job = None


def mk_font(base_size, bold=False):
    f = tkfont.Font(
        family="Segoe UI",
        size=base_size,
        weight="bold" if bold else "normal"
    )
    scalable_fonts.append((f, base_size))
    return f


F_TAG = mk_font(10, True)
F_TITLE = mk_font(24, True)
F_SUB = mk_font(10)
F_SECTION = mk_font(9, True)
F_SMALL_B = mk_font(9, True)
F_SMALL = mk_font(9)
F_LABEL_B = mk_font(11, True)
F_ENTRY = mk_font(12)
F_STAT = mk_font(20, True)
F_VIS = mk_font(12, True)
F_EMPTY = mk_font(13)
F_BTN = mk_font(10, True)


def apply_scale():
    global ui_scale

    w = max(root.winfo_width(), 1)
    h = max(root.winfo_height(), 1)

    new_scale = min(w / BASE_W, h / BASE_H)
    new_scale = max(0.8, min(new_scale, 1.6))

    if abs(new_scale - ui_scale) < 0.03:
        return

    ui_scale = new_scale

    for f, base in scalable_fonts:
        f.configure(size=max(7, int(round(base * ui_scale))))

    sidebar.config(width=int(SIDEBAR_W * ui_scale))

    for b in ROUND_BUTTONS:
        b.relayout()

    draw_bars()


def on_root_configure(event=None):
    global resize_job, is_maximized

    if event is not None and event.widget is not root:
        return

    try:
        state = root.state()
    except tk.TclError:
        state = "normal"

    if state == "zoomed":
        is_maximized = True
        maximize_button.config(text="❐ RESTORE")
    elif state == "normal":
        is_maximized = False
        maximize_button.config(text="□ MAXIMIZE")

    if resize_job is not None:
        root.after_cancel(resize_job)

    resize_job = root.after(60, apply_scale)


# ==========================================
# ROUNDED BUTTON WIDGET
# ==========================================

def lighten(hex_color, amount=0.16):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    r, g, b = (int(c + (255 - c) * amount) for c in (r, g, b))
    return f"#{r:02X}{g:02X}{b:02X}"


def darken(hex_color, amount=0.18):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    r, g, b = (int(c * (1 - amount)) for c in (r, g, b))
    return f"#{r:02X}{g:02X}{b:02X}"


def rounded_rect(cv, x1, y1, x2, y2, r, **kw):
    pts = [
        x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
        x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
        x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
    ]
    return cv.create_polygon(pts, smooth=True, **kw)


class RoundButton(tk.Canvas):
    """Rounded, flat, canvas-based button. Looks the same on every OS."""

    def __init__(self, parent, text="", command=None, bg=SECOND, fg=WHITE,
                 font=None, radius=10, padx=14, pady=9, align="center", **kw):

        try:
            parent_bg = parent.cget("bg")
        except tk.TclError:
            parent_bg = BG

        kw.pop("cursor", None)

        super().__init__(
            parent, bg=parent_bg, highlightthickness=0, bd=0,
            cursor="hand2", **kw
        )

        self._text = text
        self._command = command
        self._bg = bg
        self._fg = fg
        self._font = font or F_BTN
        self._radius = radius
        self._padx = padx
        self._pady = pady
        self._align = align
        self._state = "normal"
        self._hover = False
        self._pressed = False
        self._cursor = "hand2"

        ROUND_BUTTONS.append(self)

        self.bind("<Configure>", lambda e: self._draw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

        self.relayout()

    # ---- config API (works like tk.Button) ----
    def configure(self, cnf=None, **kw):
        if isinstance(cnf, dict):
            kw.update(cnf)

        changed = False

        for k in ("bg", "background"):
            if k in kw:
                self._bg = kw.pop(k)
                changed = True
        for k in ("fg", "foreground"):
            if k in kw:
                self._fg = kw.pop(k)
                changed = True
        if "text" in kw:
            self._text = kw.pop("text")
            changed = True
        if "state" in kw:
            self._state = kw.pop("state")
            changed = True
        if "command" in kw:
            self._command = kw.pop("command")

        for k in ("activebackground", "activeforeground", "disabledforeground"):
            kw.pop(k, None)

        if kw:
            super().configure(**kw)

        if changed:
            self.relayout()

    config = configure

    def cget(self, key):
        if key == "state":
            return self._state
        if key == "text":
            return self._text
        if key in ("bg", "background"):
            return self._bg
        if key in ("fg", "foreground"):
            return self._fg
        return super().cget(key)

    def __getitem__(self, key):
        return self.cget(key)

    # ---- layout + drawing ----
    def relayout(self):
        h = self._font.metrics("linespace") + 2 * self._pady
        w = self._font.measure(self._text) + 2 * self._padx
        super().configure(height=h, width=w)
        self._draw()

    def redraw(self):
        self._draw()

    def _draw(self):
        self.delete("all")

        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 1:
            w = self.winfo_reqwidth()
        if h <= 1:
            h = self.winfo_reqheight()

        if self._state == "disabled":
            fill, txt = DISABLED_BG, DISABLED_FG
            cursor = "arrow"
        else:
            txt = self._fg
            cursor = "hand2"
            if self._pressed:
                fill = darken(self._bg)
            elif self._hover:
                fill = lighten(self._bg)
            else:
                fill = self._bg

        if cursor != self._cursor:
            self._cursor = cursor
            super().configure(cursor=cursor)

        r = max(2, min(self._radius, h // 2 - 1, w // 2 - 1))
        rounded_rect(self, 1, 1, w - 1, h - 1, r, fill=fill, outline="")

        if self._align == "w":
            self.create_text(
                self._padx, h / 2, text=self._text, fill=txt,
                font=self._font, anchor="w"
            )
        else:
            self.create_text(
                w / 2, h / 2, text=self._text, fill=txt,
                font=self._font, anchor="center"
            )

    # ---- events ----
    def _on_enter(self, e):
        self._hover = True
        self._draw()

    def _on_leave(self, e):
        self._hover = False
        self._pressed = False
        self._draw()

    def _on_press(self, e):
        if self._state != "disabled":
            self._pressed = True
            self._draw()

    def _on_release(self, e):
        was_pressed = self._pressed
        self._pressed = False
        self._draw()

        if self._state == "disabled" or not was_pressed:
            return

        inside = 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height()
        if inside and self._command:
            self._command()


# ==========================================
# WINDOW MINIMIZE / MAXIMIZE
# ==========================================

def minimize_window():
    root.iconify()


def maximize_restore():
    global is_maximized

    try:
        if not is_maximized:
            root.state("zoomed")
            is_maximized = True
            maximize_button.config(text="❐ RESTORE")
        else:
            root.state("normal")
            is_maximized = False
            maximize_button.config(text="□ MAXIMIZE")

    except tk.TclError:
        root.state("normal")
        is_maximized = False
        maximize_button.config(text="□ MAXIMIZE")


# ==========================================
# LAYOUT GRID
# ==========================================

root.grid_rowconfigure(1, weight=1)
root.grid_columnconfigure(1, weight=1)

# ==========================================
# HEADER
# ==========================================

header = tk.Frame(root, bg=BG)
header.grid(row=0, column=0, columnspan=2, sticky="ew", padx=20, pady=(16, 12))

header_left = tk.Frame(header, bg=BG)
header_left.pack(side="left")

tk.Label(
    header_left, text="●  DSA PROJECT",
    font=F_TAG, bg=BG, fg=ACCENT
).pack(anchor="w")

tk.Label(
    header_left, text="Sorting Algorithm Visualizer",
    font=F_TITLE, bg=BG, fg=WHITE
).pack(anchor="w", pady=(2, 0))

tk.Label(
    header_left,
    text="Enter your numbers and watch the sorting in real time",
    font=F_SUB, bg=BG, fg=GREY
).pack(anchor="w")

window_controls = tk.Frame(header, bg=BG)
window_controls.pack(side="right", anchor="n")

minimize_button = RoundButton(
    window_controls, text="— MINIMIZE", command=minimize_window,
    bg=SECOND, fg=WHITE, font=F_SMALL_B, padx=12, pady=7
)
minimize_button.pack(side="left", padx=4)

maximize_button = RoundButton(
    window_controls, text="□ MAXIMIZE", command=maximize_restore,
    bg=ACCENT, fg=WHITE, font=F_SMALL_B, padx=12, pady=7
)
maximize_button.pack(side="left", padx=4)

root.bind("<Configure>", on_root_configure)

# ==========================================
# SIDEBAR
# ==========================================

sidebar = tk.Frame(root, bg=SIDEBAR, width=SIDEBAR_W)
sidebar.grid(row=1, column=0, sticky="nsew", padx=(20, 10), pady=(0, 20))
sidebar.pack_propagate(False)


def section_label(parent, text):
    tk.Label(
        parent, text=text, font=F_SECTION, bg=SIDEBAR, fg=MUTED
    ).pack(anchor="w", padx=18, pady=(16, 6))


def make_entry(parent, **kw):
    return tk.Entry(
        parent, font=F_ENTRY, bg=INPUT_BG, fg=WHITE,
        insertbackground=WHITE, relief="flat", bd=0,
        highlightthickness=1, highlightbackground=BORDER,
        highlightcolor=ACCENT, **kw
    )


# ---- Algorithm selection ----

def select_algorithm(algorithm):
    global active_algorithm

    if running:
        set_status("Finish the current sort or press Reset first", RED)
        return

    active_algorithm = algorithm

    for key, btn in tab_buttons.items():
        if key == algorithm:
            btn.config(bg=ACCENT, fg=WHITE)
        else:
            btn.config(bg=CARD, fg=GREY)

    name = ALGORITHMS[algorithm]
    start_button.config(text=f"▶  START {name}")
    root.title(f"{name.title()} Visualizer")

    set_status(f"{name} selected", CYAN)


section_label(sidebar, "ALGORITHM")

tab_buttons = {}

for key, name in ALGORITHMS.items():
    btn = RoundButton(
        sidebar, text=name,
        command=lambda k=key: select_algorithm(k),
        bg=ACCENT if key == "bubble" else CARD,
        fg=WHITE if key == "bubble" else GREY,
        font=F_BTN, padx=16, pady=10, align="w"
    )
    btn.pack(fill="x", padx=18, pady=3)
    tab_buttons[key] = btn

# ---- Order selection ----

def set_order(value):
    order_var.set(value)

    for v, b in order_buttons.items():
        if v == value:
            b.config(bg=ACCENT, fg=WHITE)
        else:
            b.config(bg=CARD, fg=GREY)


section_label(sidebar, "ORDER")

order_row = tk.Frame(sidebar, bg=SIDEBAR)
order_row.pack(fill="x", padx=18)
order_row.grid_columnconfigure(0, weight=1, uniform="ord")
order_row.grid_columnconfigure(1, weight=1, uniform="ord")

order_buttons = {}

for col, (text, val) in enumerate([("▲  ASC", "asc"), ("▼  DESC", "desc")]):
    b = RoundButton(
        order_row, text=text, command=lambda v=val: set_order(v),
        bg=ACCENT if val == "asc" else CARD,
        fg=WHITE if val == "asc" else GREY,
        font=F_BTN, pady=8
    )
    b.grid(row=0, column=col, sticky="ew", padx=(0, 4) if col == 0 else (4, 0))
    order_buttons[val] = b

# ---- Numbers input ----

section_label(sidebar, "YOUR NUMBERS")

input_entry = make_entry(sidebar)
input_entry.pack(fill="x", padx=18, ipady=7)
input_entry.insert(0, "45, 12, 78, 23, 9, 56, 34")

tk.Label(
    sidebar,
    text=f"Separate with commas or spaces (max {MAX_ITEMS})",
    font=F_SMALL, bg=SIDEBAR, fg=MUTED
).pack(anchor="w", padx=18, pady=(5, 8))

use_button = RoundButton(
    sidebar, text="USE MY NUMBERS", command=lambda: use_my_numbers(),
    bg=BLUE, fg=WHITE, font=F_BTN, pady=10
)
use_button.pack(fill="x", padx=18, pady=(0, 4))

# ---- Add one number ----

section_label(sidebar, "ADD ONE NUMBER")

add_row = tk.Frame(sidebar, bg=SIDEBAR)
add_row.pack(fill="x", padx=18)

add_entry = make_entry(add_row, width=8)
add_entry.pack(side="left", fill="x", expand=True, ipady=7)

add_button = RoundButton(
    add_row, text="+ ADD", command=lambda: add_number(),
    bg=GREEN, fg="#04251D", font=F_BTN, padx=16, pady=8
)
add_button.pack(side="right", fill="y", padx=(8, 0))

# ---- Quick actions ----

section_label(sidebar, "QUICK ACTIONS")

random_button = RoundButton(
    sidebar, text="🎲  RANDOM NUMBERS", command=lambda: generate_numbers(),
    bg=SECOND, fg=WHITE, font=F_BTN, pady=9
)
random_button.pack(fill="x", padx=18, pady=(0, 6))

action_row = tk.Frame(sidebar, bg=SIDEBAR)
action_row.pack(fill="x", padx=18)
action_row.grid_columnconfigure(0, weight=1, uniform="act")
action_row.grid_columnconfigure(1, weight=1, uniform="act")

remove_button = RoundButton(
    action_row, text="REMOVE LAST", command=lambda: remove_last(),
    bg=SECOND, fg=WHITE, font=F_BTN, pady=9
)
remove_button.grid(row=0, column=0, sticky="ew", padx=(0, 4))

clear_button = RoundButton(
    action_row, text="CLEAR ALL", command=lambda: clear_all(),
    bg=ROSE, fg=WHITE, font=F_BTN, pady=9
)
clear_button.grid(row=0, column=1, sticky="ew", padx=(4, 0))

# ==========================================
# MAIN AREA
# ==========================================

main = tk.Frame(root, bg=BG)
main.grid(row=1, column=1, sticky="nsew", padx=(10, 20), pady=(0, 20))

# ---- Stats row ----

stats_panel = tk.Frame(main, bg=BG)
stats_panel.pack(side="top", fill="x")


def create_stat_card(title, value, color, col):

    card = tk.Frame(stats_panel, bg=PANEL)
    card.grid(row=0, column=col, sticky="ew",
              padx=(0, 8) if col < 3 else (0, 0))
    stats_panel.grid_columnconfigure(col, weight=1, uniform="stat")

    tk.Frame(card, bg=color, height=3).pack(fill="x")

    tk.Label(
        card, text=title, font=F_SMALL_B, bg=PANEL, fg=GREY
    ).pack(pady=(10, 0))

    label = tk.Label(
        card, text=value, font=F_STAT, bg=PANEL, fg=color
    )
    label.pack(pady=(0, 10))

    return label


comparison_label = create_stat_card("COMPARISONS", "0", CYAN, 0)
swap_label = create_stat_card("SWAPS", "0", RED, 1)
pass_label = create_stat_card("PASSES", "0", YELLOW, 2)
items_label = create_stat_card("TOTAL NUMBERS", "0", BAR, 3)


def update_stats():
    comparison_label.config(text=str(comparisons))
    swap_label.config(text=str(swaps))
    pass_label.config(text=str(passes))
    items_label.config(text=str(len(numbers)))


# ---- Status ----

status_label = tk.Label(
    main, text="●  READY TO SORT",
    font=F_LABEL_B, bg=BG, fg=GREEN, anchor="w"
)
status_label.pack(side="top", fill="x", pady=(12, 8))


def set_status(message, color=GREEN):
    status_label.config(text=f"●  {message}", fg=color)


# ---- Controls (packed before visual panel so they never get clipped) ----

controls_panel = tk.Frame(main, bg=PANEL)
controls_panel.pack(side="bottom", fill="x", pady=(10, 0))

controls = tk.Frame(controls_panel, bg=PANEL)
controls.pack(fill="x", padx=12, pady=12)

for c in range(7):
    controls.grid_columnconfigure(c, weight=1, uniform="ctl")

control_buttons = []


def make_button(text, command, color, col, span=1, fg=WHITE):

    btn = RoundButton(
        controls, text=text, command=command,
        bg=color, fg=fg, font=F_BTN, pady=10
    )
    btn.grid(row=0, column=col, columnspan=span, padx=4, pady=(0, 8), sticky="ew")
    control_buttons.append(btn)
    return btn


def refresh_buttons():
    for b in control_buttons:
        b.redraw()


# ---- Visualization panel ----

visual_panel = tk.Frame(main, bg=PANEL)
visual_panel.pack(side="top", fill="both", expand=True)

legend = tk.Frame(visual_panel, bg=PANEL)
legend.pack(fill="x", padx=18, pady=(14, 0))

tk.Label(
    legend, text="SORTING VISUALIZATION",
    font=F_VIS, bg=PANEL, fg=WHITE
).pack(side="left")

for text, color in [
    ("Sorted", GREEN), ("Swapped", RED),
    ("Comparing", YELLOW), ("Normal", BAR)
]:
    item = tk.Frame(legend, bg=PANEL)
    item.pack(side="right", padx=7)

    tk.Label(
        item, text="●", font=F_SMALL, bg=PANEL, fg=color
    ).pack(side="left", padx=(0, 3))

    tk.Label(
        item, text=text, font=F_SMALL, bg=PANEL, fg=GREY
    ).pack(side="left")

canvas = tk.Canvas(visual_panel, bg=PANEL, highlightthickness=0, height=150)
canvas.pack(fill="both", expand=True, padx=14, pady=(8, 14))


# ==========================================
# DRAW BARS (auto adjusts to canvas size)
# ==========================================

def draw_bars(highlight=None, swapped=False):

    highlight = highlight or []

    canvas.delete("all")

    cw = max(canvas.winfo_width(), 50)
    ch = max(canvas.winfo_height(), 50)

    if not numbers:
        canvas.create_text(
            cw // 2, ch // 2,
            text="No numbers yet. Enter some on the left!",
            fill=GREY, font=F_EMPTY
        )
        return

    n = len(numbers)

    gap = max(3, min(10, int(cw / (n * 5))))

    bar_width = (cw - gap * (n + 1)) / n

    label_size = max(6, min(13, int(bar_width / 3.2)))
    label_font = ("Segoe UI", label_size, "bold")

    base_y = ch - 8
    top_space = label_size + 14
    max_height = max(base_y - top_space, 20)
    scale = max_height / max(max(numbers), 1)

    for i, number in enumerate(numbers):

        x1 = gap + i * (bar_width + gap)
        x2 = x1 + bar_width

        y2 = base_y
        y1 = y2 - number * scale
        bar_h = y2 - y1

        if i in highlight:
            color = RED if swapped else YELLOW
        elif i in sorted_indices:
            color = GREEN
        else:
            color = BAR

        r = min(7, bar_width / 3)

        if bar_width >= 8 and bar_h > 2 * r:
            rounded_rect(canvas, x1, y1, x2, y2, r, fill=color, outline="")
            canvas.create_rectangle(
                x1, y2 - r, x2, y2, fill=color, outline=""
            )
        else:
            canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="")

        canvas.create_text(
            (x1 + x2) / 2,
            max(y1 - label_size, label_size // 2 + 2),
            text=str(number),
            fill=WHITE,
            font=label_font
        )

    canvas.create_line(6, base_y + 2, cw - 6, base_y + 2, fill=BORDER)


canvas.bind("<Configure>", lambda event: draw_bars())


# ==========================================
# INPUT HELPERS
# ==========================================

def parse_entry(min_count=2):

    raw_text = input_entry.get().strip()

    parts = [p for p in re.split(r"[,\s]+", raw_text) if p]

    try:
        values = [int(p) for p in parts]
    except ValueError:
        set_status("Enter whole numbers only", RED)
        return None

    if len(values) < min_count or len(values) > MAX_ITEMS:
        set_status(f"Enter {min_count} to {MAX_ITEMS} numbers", RED)
        return None

    if any(v < MIN_VALUE or v > MAX_VALUE for v in values):
        set_status(
            f"Every number must be between {MIN_VALUE} and {MAX_VALUE}",
            RED
        )
        return None

    return values


def sync_entry():
    input_entry.delete(0, tk.END)
    input_entry.insert(0, ", ".join(map(str, original_numbers)))


def load_numbers(values, message, color=GREEN):

    global numbers, original_numbers, sorted_indices
    global comparisons, swaps, passes

    numbers = values.copy()
    original_numbers = values.copy()

    sorted_indices = set()

    comparisons = 0
    swaps = 0
    passes = 0

    update_stats()
    draw_bars()

    set_status(message, color)


def stop_animation():
    global after_id

    if after_id is not None:
        root.after_cancel(after_id)
        after_id = None


def set_idle_buttons():
    start_button.config(state="normal")
    step_button.config(state="normal")
    pause_button.config(state="disabled", text="⏸  PAUSE")
    next_step_button.config(state="disabled")
    auto_button.config(state="disabled")
    refresh_buttons()


# ==========================================
# INPUT ACTIONS
# ==========================================

def generate_numbers():

    if running:
        return

    values = [random.randint(10, 100) for _ in range(15)]

    load_numbers(values, "RANDOM NUMBERS GENERATED", CYAN)
    sync_entry()


def use_my_numbers(event=None):

    if running:
        set_status("Wait for sorting to finish or press Reset", RED)
        return

    values = parse_entry()

    if values is None:
        return

    load_numbers(values, f"{len(values)} NUMBERS READY. Press START!", GREEN)


def add_number(event=None):

    global comparisons, swaps, passes

    if running:
        set_status("Cannot add a number while sorting", RED)
        return

    try:
        value = int(add_entry.get().strip())
    except ValueError:
        set_status("Enter a valid number", RED)
        return

    if not MIN_VALUE <= value <= MAX_VALUE:
        set_status(f"Number must be between {MIN_VALUE} and {MAX_VALUE}", RED)
        return

    if input_entry.get().strip():
        current = parse_entry(min_count=1)
        if current is None:
            return
    else:
        current = []

    if len(current) >= MAX_ITEMS:
        set_status(f"Maximum {MAX_ITEMS} numbers allowed", RED)
        return

    current.append(value)

    original_numbers[:] = current
    numbers[:] = current

    sorted_indices.clear()

    comparisons = swaps = passes = 0

    sync_entry()
    add_entry.delete(0, tk.END)

    update_stats()
    draw_bars()

    set_status(f"{value} ADDED", GREEN)


def remove_last():

    global comparisons, swaps, passes

    if running:
        return

    if input_entry.get().strip():
        values = parse_entry(min_count=1)
        if values is None:
            return
    else:
        values = original_numbers.copy()

    if not values:
        set_status("No numbers to remove", YELLOW)
        return

    removed = values.pop()

    original_numbers[:] = values
    numbers[:] = values

    sorted_indices.clear()

    comparisons = swaps = passes = 0

    sync_entry()
    update_stats()
    draw_bars()

    if len(values) < 2:
        set_status(
            f"{removed} REMOVED. You need at least 2 numbers to sort",
            YELLOW
        )
    else:
        set_status(f"{removed} REMOVED", YELLOW)


def clear_all():

    global numbers, original_numbers, sorted_indices
    global comparisons, swaps, passes

    if running:
        return

    numbers = []
    original_numbers = []
    sorted_indices = set()

    comparisons = swaps = passes = 0

    input_entry.delete(0, tk.END)
    add_entry.delete(0, tk.END)

    update_stats()
    draw_bars()

    set_status("ALL CLEARED. ENTER NEW NUMBERS", CYAN)


# ==========================================
# BUBBLE SORT ALGORITHM
# ==========================================

def bubble_sort():

    global comparisons, swaps, passes

    n = len(numbers)

    for i in range(n - 1):

        swapped_in_pass = False

        passes = i + 1

        for j in range(n - i - 1):

            comparisons += 1

            a = numbers[j]
            b = numbers[j + 1]

            if order_var.get() == "asc":
                should_swap = a > b
            else:
                should_swap = a < b

            if should_swap:
                numbers[j], numbers[j + 1] = b, a
                swaps += 1
                swapped_in_pass = True

            yield [j, j + 1], should_swap

        sorted_indices.add(n - i - 1)

        if not swapped_in_pass:
            sorted_indices.update(range(n))
            break

    sorted_indices.update(range(n))


# ==========================================
# QUICK SORT ALGORITHM
# ==========================================

def quick_sort():
    """Quick Sort generator: animates comparisons and swaps."""

    def partition(low, high):

        global comparisons, swaps, passes

        pivot = numbers[high]
        i = low - 1

        passes += 1

        for j in range(low, high):

            comparisons += 1

            yield [j, high], False

            if order_var.get() == "asc":
                should_move = numbers[j] <= pivot
            else:
                should_move = numbers[j] >= pivot

            if should_move:

                i += 1

                if i != j:
                    numbers[i], numbers[j] = numbers[j], numbers[i]
                    swaps += 1
                    yield [i, j], True

        if i + 1 != high:
            numbers[i + 1], numbers[high] = numbers[high], numbers[i + 1]
            swaps += 1
            yield [i + 1, high], True

        return i + 1

    def sort_range(low, high):

        if low < high:
            pivot_index = yield from partition(low, high)

            yield from sort_range(low, pivot_index - 1)
            yield from sort_range(pivot_index + 1, high)

    if numbers:
        yield from sort_range(0, len(numbers) - 1)

    sorted_indices.update(range(len(numbers)))


# ==========================================
# INSERTION SORT ALGORITHM
# ==========================================

def insertion_sort():
    """Insertion Sort generator: inserts each element into its place in the sorted part."""

    global comparisons, swaps, passes

    n = len(numbers)

    if n:
        sorted_indices.add(0)

    for i in range(1, n):

        passes = i
        j = i

        while j > 0:

            comparisons += 1

            a = numbers[j - 1]
            b = numbers[j]

            if order_var.get() == "asc":
                should_swap = a > b
            else:
                should_swap = a < b

            if should_swap:
                numbers[j - 1], numbers[j] = b, a
                swaps += 1
                yield [j - 1, j], True
                j -= 1
            else:
                yield [j - 1, j], False
                break

        sorted_indices.add(i)

    sorted_indices.update(range(n))


# ==========================================
# SELECTION SORT ALGORITHM
# ==========================================

def selection_sort():
    """Selection Sort generator: finds the min/max in each pass and moves it to the front."""

    global comparisons, swaps, passes

    n = len(numbers)

    for i in range(n - 1):

        passes = i + 1
        best = i

        for j in range(i + 1, n):

            comparisons += 1

            yield [best, j], False

            if order_var.get() == "asc":
                better = numbers[j] < numbers[best]
            else:
                better = numbers[j] > numbers[best]

            if better:
                best = j

        if best != i:
            numbers[i], numbers[best] = numbers[best], numbers[i]
            swaps += 1
            yield [i, best], True

        sorted_indices.add(i)

    sorted_indices.update(range(n))


SORT_FUNCTIONS = {
    "bubble": bubble_sort,
    "quick": quick_sort,
    "insertion": insertion_sort,
    "selection": selection_sort,
}


# ==========================================
# SORTING COMPLETE
# ==========================================

def finish_sort():

    global running, paused, step_mode, after_id

    running = False
    paused = False
    step_mode = False

    after_id = None

    draw_bars()
    update_stats()

    set_status(
        f"SORTING COMPLETE! {comparisons} comparisons, {swaps} swaps",
        GREEN
    )

    set_idle_buttons()


# ==========================================
# AUTOMATIC SORTING
# ==========================================

def animate_sort():

    global after_id

    if not running or paused or step_mode:
        return

    try:
        highlight, swapped = next(sort_generator)
    except StopIteration:
        finish_sort()
        return

    draw_bars(highlight, swapped)
    update_stats()

    after_id = root.after(speed_slider.get(), animate_sort)


def start_sort(event=None):

    global running, paused, step_mode, sort_generator

    if running:
        return

    values = parse_entry()

    if values is None:
        return

    load_numbers(values, "SORTING IN PROGRESS...", CYAN)

    running = True
    paused = False
    step_mode = False

    sort_generator = SORT_FUNCTIONS[active_algorithm]()

    start_button.config(state="disabled")
    step_button.config(state="disabled")
    pause_button.config(state="normal", text="⏸  PAUSE")
    next_step_button.config(state="disabled")
    auto_button.config(state="disabled")
    refresh_buttons()

    animate_sort()


# ==========================================
# PAUSE / RESUME
# ==========================================

def toggle_pause():

    global paused

    if not running or step_mode:
        return

    if not paused:
        paused = True
        stop_animation()
        pause_button.config(text="▶  RESUME")
        set_status("PAUSED", YELLOW)
    else:
        paused = False
        pause_button.config(text="⏸  PAUSE")
        set_status("SORTING IN PROGRESS...", CYAN)
        animate_sort()


# ==========================================
# STEP BY STEP SORTING
# ==========================================

def start_step_sort():

    global running, paused, step_mode, sort_generator

    if running:
        return

    values = parse_entry()

    if values is None:
        return

    load_numbers(values, "STEP BY STEP MODE READY", CYAN)

    running = True
    paused = True
    step_mode = True

    sort_generator = SORT_FUNCTIONS[active_algorithm]()

    start_button.config(state="disabled")
    step_button.config(state="disabled")
    pause_button.config(state="disabled", text="⏸  PAUSE")
    next_step_button.config(state="normal")
    auto_button.config(state="normal")
    refresh_buttons()

    set_status("STEP MODE: press NEXT STEP", CYAN)


def next_step():

    if not running or not step_mode:
        return

    try:
        highlight, swapped = next(sort_generator)
    except StopIteration:
        finish_sort()
        return

    draw_bars(highlight, swapped)
    update_stats()


def auto_continue():

    global paused, step_mode

    if not running or not step_mode:
        return

    step_mode = False
    paused = False

    next_step_button.config(state="disabled")
    auto_button.config(state="disabled")
    pause_button.config(state="normal", text="⏸  PAUSE")
    refresh_buttons()

    set_status("SORTING IN PROGRESS...", CYAN)

    animate_sort()


# ==========================================
# RESET
# ==========================================

def reset_sort():

    global running, paused, step_mode, sort_generator
    global numbers, sorted_indices, comparisons, swaps, passes

    stop_animation()

    running = False
    paused = False
    step_mode = False
    sort_generator = None

    numbers = original_numbers.copy()
    sorted_indices = set()

    comparisons = swaps = passes = 0

    set_idle_buttons()
    update_stats()
    draw_bars()

    set_status("RESET DONE. Original numbers restored", CYAN)


# ==========================================
# CONTROL BAR BUTTONS
# ==========================================

start_button = make_button(
    "▶  START BUBBLE SORT", start_sort, GREEN, 0, 2, fg="#04251D"
)
step_button = make_button("STEP MODE", start_step_sort, ACCENT, 2)
pause_button = make_button("⏸  PAUSE", toggle_pause, YELLOW, 3, fg="#2A1A00")
next_step_button = make_button("NEXT STEP", next_step, BLUE, 4)
auto_button = make_button("AUTO", auto_continue, CYAN, 5, fg="#032B33")
reset_button = make_button("↺  RESET", reset_sort, SECOND, 6)

# Speed row
speed_frame = tk.Frame(controls, bg=PANEL)
speed_frame.grid(row=1, column=0, columnspan=7, sticky="ew", padx=4)

tk.Label(
    speed_frame, text="DELAY (ms)",
    font=F_SMALL_B, bg=PANEL, fg=GREY
).pack(side="left", padx=(4, 10))

speed_slider = tk.Scale(
    speed_frame, from_=20, to=1000, orient="horizontal",
    bg=PANEL, fg=WHITE, troughcolor=INPUT_BG, highlightthickness=0, bd=0,
    activebackground=ACCENT, sliderrelief="flat", font=F_SMALL
)
speed_slider.set(300)
speed_slider.pack(side="left", fill="x", expand=True)

# ==========================================
# KEYBOARD SHORTCUTS
# ==========================================

input_entry.bind("<Return>", use_my_numbers)
add_entry.bind("<Return>", add_number)

# ==========================================
# START APP
# ==========================================

load_numbers([45, 12, 78, 23, 9, 56, 34], "READY TO SORT", GREEN)
set_idle_buttons()

root.after(150, apply_scale)
root.mainloop()
