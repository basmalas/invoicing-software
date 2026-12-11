"""
main.py - start the application with:   python main.py

Main window: welcome text + a menu (and big buttons) to open every sub-window.

HOW TEAMMATES PLUG IN THEIR WINDOW
----------------------------------
Create your file (e.g. products_window.py) with a class that takes (parent, conn):

    class ProductsWindow:
        def __init__(self, parent, conn):
            self.win = Toplevel(parent)
            ...

Until a file exists, its menu item shows a "coming soon" message,
so the app always runs even if a part isn't finished yet.
"""

import importlib
from tkinter import *
from tkinter import messagebox

import database as db
import theme

# (menu text, module file name, class name)
WINDOWS = [
    ("Partners / Partnerek",         "partners_window",      "PartnersWindow"),
    ("Products / Termékek",          "products_window",      "ProductsWindow"),
    ("Invoices / Számlák",           "invoices_window",      "InvoicesWindow"),
    ("Invoice items / Számlatételek", "invoice_items_window", "InvoiceItemsWindow"),
]
REPORTS = ("Reports / Kimutatások", "reports_window", "ReportsWindow")

# These windows open their own connection, so they get the database file name
# instead of the open connection.
USE_DB_PATH = {"ProductsWindow", "InvoicesWindow"}


def open_window(root, conn, module_name, class_name, title):
    try:
        module = importlib.import_module(module_name)
    except ModuleNotFoundError as ex:
        if ex.name == module_name:
            messagebox.showinfo("Coming soon", f"'{title}' is not finished yet.")
            return
        raise
    window_class = getattr(module, class_name)
    if class_name == "InvoicesWindow":
        from invoice_items_window import InvoiceItemsWindow

        def open_items(invoice_id, on_close_callback=None):
            return InvoiceItemsWindow(
                invoices_window, conn, invoice_id,
                on_close_callback=on_close_callback
            )

        invoices_window = window_class(root, db.DB_NAME, open_items_callback=open_items)
    elif class_name in USE_DB_PATH:
        window_class(root, db.DB_NAME)
    else:
        window_class(root, conn)


def main():
    conn = db.init_database()

    root = Tk()
    root.title("Invoicing Software / Számlázó program")
    root.geometry("640x560")
    root.minsize(600, 520)
    theme.apply_theme(root)

    # ---------- menu bar ----------
    menubar = Menu(root)
    root.config(menu=menubar)

    file_menu = Menu(menubar, tearoff=0)
    file_menu.add_command(label="Exit / Kilépés", command=root.destroy)
    menubar.add_cascade(label="File", menu=file_menu)

    tables_menu = Menu(menubar, tearoff=0)
    for title, module_name, class_name in WINDOWS:
        tables_menu.add_command(
            label=title,
            command=lambda m=module_name, c=class_name, t=title: open_window(root, conn, m, c, t))
    menubar.add_cascade(label="Tables / Táblák", menu=tables_menu)

    reports_menu = Menu(menubar, tearoff=0)
    reports_menu.add_command(
        label=REPORTS[0],
        command=lambda: open_window(root, conn, REPORTS[1], REPORTS[2], REPORTS[0]))
    menubar.add_cascade(label="Reports", menu=reports_menu)

    # ---------- welcome banner ----------
    header = Frame(root, bg=theme.HEADER_BG)
    header.pack(fill=X)
    Label(header, text="Welcome! / Üdvözöljük!", font=("Segoe UI", 22, "bold"),
          bg=theme.HEADER_BG, fg="white").pack(pady=(22, 2))
    Label(header, text="Invoicing Software · Számlázó program", font=("Segoe UI", 12),
          bg=theme.HEADER_BG, fg="#C9D0FF").pack(pady=(0, 20))

    Label(root, text="Choose what you want to manage", fg=theme.MUTED).pack(pady=(16, 6))

    # ---------- menu cards (2 columns) ----------
    cards = Frame(root)
    cards.pack(padx=30, fill=BOTH, expand=True)
    cards.columnconfigure(0, weight=1)
    cards.columnconfigure(1, weight=1)

    card_info = {
        "PartnersWindow":     ("#4C5FD5", "#3A4BB8", "Customers we invoice"),
        "ProductsWindow":     ("#2F9E6E", "#25805A", "Things we sell"),
        "InvoicesWindow":     ("#E58E26", "#C6771B", "Invoice headers & status"),
        "InvoiceItemsWindow": ("#8E5CD9", "#7547BF", "Lines on each invoice"),
        "ReportsWindow":      ("#D94F8C", "#BC3D75", "Charts & statistics"),
    }
    for i, (title, module_name, class_name) in enumerate(WINDOWS + [REPORTS]):
        colour, dark, subtitle = card_info[class_name]
        Button(cards, text=f"{title}\n{subtitle}", justify=CENTER,
               font=("Segoe UI", 11, "bold"), bg=colour, activebackground=dark,
               fg="white", height=3, wraplength=240,
               command=lambda m=module_name, c=class_name, t=title: open_window(root, conn, m, c, t)
               ).grid(row=i // 2, column=i % 2, columnspan=2 if i == 4 else 1,
                      sticky="nsew", padx=6, pady=6)

    Button(root, text="Exit / Kilépés", bg=theme.GREY, activebackground=theme.GREY_DARK,
           width=20, command=root.destroy).pack(pady=(8, 18))

    root.mainloop()
    conn.close()


if __name__ == "__main__":
    main()
