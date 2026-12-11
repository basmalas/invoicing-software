import sqlite3
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd

class ForeignRecordsWindow(tk.Toplevel):
    """Generic read-only window to display linked foreign-key rows."""

    def __init__(self, parent, title, columns, rows):
        super().__init__(parent)
        self.title(title)
        self.geometry("720x360")

        if not rows:
            tk.Label(
                self,
                text="No linked records found in the database.",
                font=("Arial", 11),
                pady=40
            ).pack()
            return

        frame = tk.Frame(self, padx=10, pady=10)
        frame.pack(fill="both", expand=True)

        tree = ttk.Treeview(frame, columns=columns, show="headings")
        for col in columns:
            tree.heading(col, text=col.replace("_", " ").title())
            tree.column(col, width=130, anchor="center")

        for r in rows:
            tree.insert("", "end", values=r)

        sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscroll=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

def export_query_to_excel(db_path, query, columns, default_filename):
    path = filedialog.asksaveasfilename(
        defaultextension=".xlsx",
        filetypes=[("Excel Workbook", "*.xlsx")],
        initialfile=default_filename
    )
    if not path:
        return
    try:
        with sqlite3.connect(db_path) as conn:
            df = pd.read_sql_query(query, conn)
        df.columns = columns
        df.to_excel(path, index=False)
        messagebox.showinfo("Export Successful", f"Exported {len(df)} rows to:\n{path}")
    except Exception as e:
        messagebox.showerror("Export Error", f"Failed to export Excel file:\n{e}")
