"""theme.py - colours, fonts and reusable, nicely styled widgets.

Palette: taxi-yellow + midnight blue. Every screen imports from here so the
whole application looks consistent (usability requirement #2).
"""
import tkinter as tk
from tkinter import ttk

APP_NAME = "Taxi Booking System"
SLOGAN = "Tap. Ride. Arrive."

YELLOW = "#FFC20E"
YELLOW_DARK = "#E5A800"
DARK = "#1F2430"
DARK_2 = "#2B3142"
BG = "#F4F6FB"
WHITE = "#FFFFFF"
TEXT = "#2D3142"
MUTED = "#8A90A2"
BORDER = "#DDE1EA"
GREEN = "#2EB872"
RED = "#E5484D"
BLUE = "#3B82F6"
PURPLE = "#8B5CF6"

STATUS_COLORS = {"Pending": "#B7791F", "Confirmed": "#2563EB", "Completed": "#1E9E5A",
                 "Cancelled": "#8A90A2", "Rejected": "#D14343"}

FONT = "Segoe UI"


def font(size=11, weight="normal"):
    return (FONT, size, weight)


# ---------------------------------------------------------------------------
# ttk styling (tables, combobox, scrollbars)
# ---------------------------------------------------------------------------
def apply_styles(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("Treeview", background=WHITE, fieldbackground=WHITE, foreground=TEXT,
                    rowheight=32, font=font(10), borderwidth=0)
    style.configure("Treeview.Heading", background=DARK, foreground=WHITE,
                    font=font(10, "bold"), relief="flat", padding=8)
    style.map("Treeview.Heading", background=[("active", DARK_2)])
    style.map("Treeview", background=[("selected", YELLOW)], foreground=[("selected", DARK)])
    style.configure("TCombobox", fieldbackground="#F7F8FB", background=YELLOW, foreground=TEXT,
                    arrowcolor=DARK, padding=6, bordercolor=BORDER)
    style.map("TCombobox", fieldbackground=[("readonly", "#F7F8FB")],
              bordercolor=[("focus", YELLOW_DARK)])
    style.configure("Vertical.TScrollbar", background=BORDER, troughcolor=BG, bordercolor=BG,
                    arrowcolor=DARK)
    root.option_add("*TCombobox*Listbox.font", font(10))
    root.option_add("*TCombobox*Listbox.selectBackground", YELLOW)
    root.option_add("*TCombobox*Listbox.selectForeground", DARK)


# ---------------------------------------------------------------------------
# Widgets
# ---------------------------------------------------------------------------
class HoverButton(tk.Button):
    """Flat button that changes colour when the mouse is over it."""

    def __init__(self, parent, text, command=None, bg=YELLOW, fg=DARK, hover=YELLOW_DARK,
                 size=11, **kw):
        padx = kw.pop("padx", 18)
        pady = kw.pop("pady", 8)
        super().__init__(parent, text=text, command=command, bg=bg, fg=fg, activebackground=hover,
                         activeforeground=fg, relief="flat", bd=0, cursor="hand2",
                         font=font(size, "bold"), padx=padx, pady=pady, **kw)
        self._bg, self._hover = bg, hover
        self.bind("<Enter>", lambda e: self.config(bg=self._hover))
        self.bind("<Leave>", lambda e: self.config(bg=self._bg))


class FormField(tk.Frame):
    """Label + entry with a yellow focus border."""

    def __init__(self, parent, label, show="", bg=WHITE, width=28):
        super().__init__(parent, bg=bg)
        tk.Label(self, text=label, font=font(9, "bold"), fg=MUTED, bg=bg, anchor="w").pack(fill="x")
        self.var = tk.StringVar()
        self.entry = tk.Entry(self, textvariable=self.var, show=show, font=font(11), relief="flat",
                              bg="#F7F8FB", fg=TEXT, insertbackground=TEXT, highlightthickness=1,
                              highlightbackground=BORDER, highlightcolor=YELLOW_DARK, width=width)
        self.entry.pack(fill="x", ipady=7, pady=(3, 0))

    def get(self, strip=True):
        value = self.var.get()
        return value.strip() if strip else value

    def set(self, value):
        self.var.set(value)

    def clear(self):
        self.var.set("")


class Card(tk.Frame):
    """White panel with a thin border."""

    def __init__(self, parent, **kw):
        super().__init__(parent, bg=WHITE, highlightthickness=1, highlightbackground=BORDER, **kw)


class StatCard(tk.Frame):
    """Dashboard number tile with a coloured stripe."""

    def __init__(self, parent, title, value, color=YELLOW):
        super().__init__(parent, bg=WHITE, highlightthickness=1, highlightbackground=BORDER)
        tk.Frame(self, bg=color, width=6).pack(side="left", fill="y")
        inner = tk.Frame(self, bg=WHITE)
        inner.pack(side="left", fill="both", expand=True, padx=16, pady=14)
        self.value_lbl = tk.Label(inner, text=value, font=font(21, "bold"), fg=DARK, bg=WHITE)
        self.value_lbl.pack(anchor="w")
        tk.Label(inner, text=title, font=font(10), fg=MUTED, bg=WHITE).pack(anchor="w")


def stat_row(parent, items):
    """items = [(title, value, colour), ...] laid out in equal columns."""
    row = tk.Frame(parent, bg=BG)
    row.pack(fill="x", pady=(0, 16))
    for i, (title, value, color) in enumerate(items):
        row.columnconfigure(i, weight=1, uniform="stat")
        StatCard(row, title, value, color).grid(row=0, column=i, sticky="nsew",
                                                padx=(0 if i == 0 else 8, 0 if i == len(items) - 1 else 8))
    return row


def make_table(parent, columns, height=12):
    """columns = [(heading, width, anchor), ...]. Returns (frame, tree)."""
    frame = tk.Frame(parent, bg=WHITE, highlightthickness=1, highlightbackground=BORDER)
    tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings", height=height,
                        selectmode="browse")
    for heading, width, anchor in columns:
        tree.heading(heading, text=heading)
        tree.column(heading, width=width, minwidth=50, anchor=anchor)
    vsb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=vsb.set)
    tree.pack(side="left", fill="both", expand=True)
    vsb.pack(side="right", fill="y")
    for status, colour in STATUS_COLORS.items():
        tree.tag_configure(status, foreground=colour)
    return frame, tree


def clear_table(tree):
    tree.delete(*tree.get_children())


class Dialog(tk.Toplevel):
    """Modal pop-up with a dark header; put widgets inside self.body."""

    def __init__(self, parent, title, width=400, height=320):
        super().__init__(parent)
        top = parent.winfo_toplevel()
        self.title(title)
        self.configure(bg=WHITE)
        self.resizable(False, False)
        self.transient(top)
        x = top.winfo_x() + (top.winfo_width() - width) // 2
        y = top.winfo_y() + (top.winfo_height() - height) // 2
        self.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")
        head = tk.Frame(self, bg=DARK)
        head.pack(fill="x")
        tk.Label(head, text=title, font=font(13, "bold"), fg=YELLOW, bg=DARK, pady=12).pack()
        self.body = tk.Frame(self, bg=WHITE)
        self.body.pack(fill="both", expand=True, padx=24, pady=16)
        try:
            self.wait_visibility()
            self.grab_set()
        except tk.TclError:
            pass


# ---------------------------------------------------------------------------
# Taxi illustration drawn with canvas shapes (no image files needed)
# ---------------------------------------------------------------------------
def draw_taxi(canvas, cx, cy, s=1.0):
    def p(*pts):
        return [v * s + (cx if i % 2 == 0 else cy) for i, v in enumerate(pts)]

    # speed lines
    for dy, length in ((-8, 60), (6, 90), (20, 50)):
        canvas.create_line(*p(-175 - length / 2, dy, -125, dy), fill="#3A4157", width=3 * s,
                           capstyle="round")
    # body
    canvas.create_rectangle(*p(-115, -12, 115, 38), fill=YELLOW, outline=YELLOW_DARK, width=2)
    canvas.create_polygon(*p(-60, -12, -38, -56, 48, -56, 78, -12), fill=YELLOW,
                          outline=YELLOW_DARK, width=2)
    # windows
    canvas.create_polygon(*p(-50, -14, -33, -48, -3, -48, -3, -14), fill="#BFE3FF", outline=DARK)
    canvas.create_polygon(*p(3, -14, 3, -48, 40, -48, 64, -14), fill="#BFE3FF", outline=DARK)
    # roof sign
    canvas.create_rectangle(*p(-20, -70, 20, -56), fill=WHITE, outline=DARK)
    canvas.create_text(cx, cy - 63 * s, text="TAXI", fill=DARK, font=(FONT, max(int(7 * s), 6), "bold"))
    # checker stripe
    for i in range(14):
        colour = DARK if i % 2 == 0 else YELLOW
        canvas.create_rectangle(*p(-112 + i * 16, 12, -96 + i * 16, 20), fill=colour, outline=DARK)
    # lights
    canvas.create_oval(*p(104, 2, 118, 16), fill="#FFF7C2", outline=DARK)
    canvas.create_oval(*p(-118, 2, -106, 14), fill=RED, outline=DARK)
    # wheels
    for wx in (-65, 65):
        canvas.create_oval(*p(wx - 21, 20, wx + 21, 62), fill="#111111", outline="#111111")
        canvas.create_oval(*p(wx - 9, 32, wx + 9, 50), fill="#9AA1B5", outline="#9AA1B5")
