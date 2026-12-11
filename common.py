"""
common.py - shared GUI pieces:
    make_table(...)            a Treeview (selectable table) with a scrollbar
    fill_table(...)            put rows from the database into the table
    show_invoice_items(...)    window: items of one invoice
    show_product(...)          window: details of one product

The "show related rows in a new window" requirement works as a chain:
    Partner -> its Invoices -> an Invoice's Items -> the Product
Teammates can reuse show_invoice_items() from their Invoices window.
"""

from tkinter import *
from tkinter import ttk, messagebox

import database as db


def make_table(parent, columns, headings, widths=None, height=12):
    """Create a Treeview inside its own frame with a vertical scrollbar.
    Returns the Treeview. The frame is already packed."""
    frame = Frame(parent)
    frame.pack(fill=BOTH, expand=True, padx=10, pady=5)

    tree = ttk.Treeview(frame, columns=columns, show="headings",
                        height=height, selectmode="browse")
    for i, col in enumerate(columns):
        tree.heading(col, text=headings[i])
        w = widths[i] if widths else 120
        tree.column(col, width=w, anchor=W)

    scrollbar = ttk.Scrollbar(frame, orient=VERTICAL, command=tree.yview)
    tree.configure(yscrollcommand=scrollbar.set)
    tree.pack(side=LEFT, fill=BOTH, expand=True)
    scrollbar.pack(side=RIGHT, fill=Y)
    return tree


def fill_table(tree, rows):
    """Remove everything from the Treeview and insert the new rows."""
    for item in tree.get_children():
        tree.delete(item)
    for row in rows:
        tree.insert("", END, values=row)


def selected_values(tree):
    """Return the values of the selected row, or None."""
    selection = tree.selection()
    if not selection:
        return None
    return tree.item(selection[0])["values"]


def format_money(value):
    return f"{float(value):,.0f} Ft".replace(",", " ")


# --------------------------------------------------------------------------
# Drill-down windows
# --------------------------------------------------------------------------

def show_invoice_items(parent, conn, invoice_id):
    win = Toplevel(parent)
    win.title(f"Items of invoice #{invoice_id} / Számla tételei")
    win.geometry("650x350")

    Label(win, text=f"Items of invoice #{invoice_id}", font="Arial 14 bold").pack(pady=5)

    tree = make_table(win,
                      columns=("id", "product_id", "product", "qty", "price", "total"),
                      headings=("Item ID", "Product ID", "Product", "Quantity", "Unit price", "Line total"),
                      widths=(60, 80, 180, 70, 100, 110))

    rows = db.select_items_by_invoice(conn, invoice_id)
    fill_table(tree, [(r[0], r[1], r[2], r[3], format_money(r[4]), format_money(r[5])) for r in rows])

    if not rows:
        Label(win, text="This invoice has no items yet.", fg="gray").pack()

    def open_product():
        values = selected_values(tree)
        if values is None:
            messagebox.showwarning("No selection", "Select an item first.", parent=win)
            return
        show_product(win, conn, values[1])

    Button(win, text="Show product / Termék megtekintése", command=open_product).pack(pady=5)


def show_product(parent, conn, product_id):
    product = db.select_product(conn, product_id)
    if product is None:
        messagebox.showerror("Error", "Product not found.", parent=parent)
        return

    win = Toplevel(parent)
    win.title(f"Product #{product_id} / Termék")
    win.geometry("350x220")

    labels = ("ID", "Name", "SKU", "Unit price", "Tax rate", "Stock")
    values = (product[0], product[1], product[2], format_money(product[3]),
              f"{product[4]:g}%", product[5])
    for i in range(len(labels)):
        Label(win, text=labels[i] + ":", font="Arial 11 bold").grid(row=i, column=0, sticky=E, padx=10, pady=4)
        Label(win, text=values[i], font="Arial 11").grid(row=i, column=1, sticky=W, padx=10, pady=4)
