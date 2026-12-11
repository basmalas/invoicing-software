"""
theme.py - colours and fonts for the whole application.

apply_theme(root) is called once in main.py. It:
  1. sets default colours/fonts for every normal Tk widget (option database)
  2. styles the ttk widgets (tables, dropdowns, scrollbars)
  3. colours buttons by what they do (Add = green, Delete = red, ...)
     every time a new window opens

Nobody has to change their own window file - it all happens here.
"""

import tkinter as tk
from tkinter import ttk

# ---------- colour palette ----------
BG = "#F3F5FB"          # window background
CARD = "#FFFFFF"        # table / entry background
TEXT = "#1F2A44"        # normal text
MUTED = "#6B7591"       # secondary text
PRIMARY = "#4C5FD5"     # main colour (indigo)
PRIMARY_DARK = "#3A4BB8"
HEADER_BG = "#2E3A87"   # top banner of the main window
SELECT = "#DCE1FB"      # selected table row
BORDER = "#D5DAEA"

GREEN, GREEN_DARK = "#2F9E6E", "#25805A"
RED, RED_DARK = "#D9534F", "#B94340"
ORANGE, ORANGE_DARK = "#E58E26", "#C6771B"
GREY, GREY_DARK = "#8A93AD", "#737C96"

FONT = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")

# Button text (lower case) -> colour. First match wins.
BUTTON_COLOURS = [
    (("delete", "törlés", "remove"), RED, RED_DARK),
    (("add", "create", "save", "mentés", "hozzáadás", "update"), GREEN, GREEN_DARK),
    (("show", "view", "manage", "tételek", "számlák", "megtekintése"), ORANGE, ORANGE_DARK),
    (("clear", "close", "exit", "kilépés"), GREY, GREY_DARK),
]


def apply_theme(root):
    # 1) defaults for classic Tk widgets
    root.option_add("*Font", FONT)
    root.option_add("*Background", BG)
    root.option_add("*Foreground", TEXT)
    root.option_add("*Entry.Background", CARD)
    root.option_add("*Entry.relief", "flat")
    root.option_add("*Entry.borderWidth", 3)
    root.option_add("*Entry.highlightThickness", 1)
    root.option_add("*Entry.highlightColor", PRIMARY)
    root.option_add("*Entry.highlightBackground", BORDER)
    root.option_add("*Button.Background", PRIMARY)
    root.option_add("*Button.Foreground", "white")
    root.option_add("*Button.activeBackground", PRIMARY_DARK)
    root.option_add("*Button.activeForeground", "white")
    root.option_add("*Button.relief", "flat")
    root.option_add("*Button.borderWidth", 0)
    root.option_add("*Button.cursor", "hand2")
    root.option_add("*Button.padX", 10)
    root.option_add("*Button.padY", 4)
    root.option_add("*Button.Font", FONT_BOLD)
    root.option_add("*Labelframe.Foreground", PRIMARY)
    root.option_add("*Labelframe.Font", FONT_BOLD)
    root.option_add("*Menu.Background", CARD)
    root.option_add("*Menu.activeBackground", PRIMARY)
    root.option_add("*Menu.activeForeground", "white")
    root.configure(bg=BG)

    # 2) ttk widgets
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=BG, foreground=TEXT, font=FONT)
    style.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=TEXT,
                    rowheight=26, bordercolor=BORDER, borderwidth=1)
    style.map("Treeview", background=[("selected", SELECT)], foreground=[("selected", TEXT)])
    style.configure("Treeview.Heading", background=PRIMARY, foreground="white",
                    font=FONT_BOLD, relief="flat", padding=5)
    style.map("Treeview.Heading", background=[("active", PRIMARY_DARK)])
    style.configure("TCombobox", fieldbackground=CARD, background=CARD, arrowcolor=PRIMARY,
                    bordercolor=BORDER, padding=3)
    style.map("TCombobox", fieldbackground=[("readonly", CARD)],
              selectbackground=[("readonly", CARD)], selectforeground=[("readonly", TEXT)])
    style.configure("TButton", background=PRIMARY, foreground="white", font=FONT_BOLD,
                    borderwidth=0, padding=(12, 6))
    style.map("TButton", background=[("active", PRIMARY_DARK)])
    style.configure("TLabel", background=BG, foreground=TEXT)
    style.configure("TFrame", background=BG)
    style.configure("Vertical.TScrollbar", background=BORDER, troughcolor=BG,
                    arrowcolor=PRIMARY, bordercolor=BG)

    # 3) colour the buttons of every window when it appears
    root.bind_class("Toplevel", "<Map>", lambda e: decorate(e.widget), add="+")


def _button_colour(text):
    t = text.lower()
    for words, colour, dark in BUTTON_COLOURS:
        if any(w in t for w in words):
            return colour, dark
    return None


def decorate(widget):
    """Walk through a window and colour its buttons by their text,
    and give tables striped rows."""
    if getattr(widget, "_themed", False):
        return
    widget._themed = True
    _decorate_children(widget)


def _decorate_children(widget):
    for child in widget.winfo_children():
        if isinstance(child, tk.Button):
            colours = _button_colour(child.cget("text"))
            if colours:
                child.configure(bg=colours[0], activebackground=colours[1])
        elif isinstance(child, ttk.Treeview):
            child.tag_configure("odd", background="#F6F7FD")
            _stripe(child)
        _decorate_children(child)


def _stripe(tree):
    """Give every second row a light background - also after the table is refreshed."""
    for i, item in enumerate(tree.get_children()):
        tree.item(item, tags=("odd",) if i % 2 else ())

    original_insert = tree.insert

    def striped_insert(parent, index, iid=None, **kw):
        if "tags" not in kw:
            kw["tags"] = ("odd",) if len(tree.get_children(parent)) % 2 else ()
        return original_insert(parent, index, iid, **kw)

    tree.insert = striped_insert
