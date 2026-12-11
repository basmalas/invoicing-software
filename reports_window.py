"""Read-only invoice reports using SQLite, pandas, matplotlib and Tkinter."""
import tkinter as tk
from tkinter import ttk, messagebox
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.ticker import StrMethodFormatter, MaxNLocator


def product_summary(conn):
    data = pd.read_sql_query('''SELECT p.id, p.name, p.sku, i.quantity
        FROM invoice_items i JOIN products p ON p.id = i.product_id
        JOIN invoices v ON v.id = i.invoice_id
        WHERE v.status IN ('Issued', 'Paid', 'Overdue')''', conn)
    return data.groupby(['id', 'name', 'sku'], as_index=False)['quantity'].sum()


def invoice_summary(conn):
    data = pd.read_sql_query('''SELECT v.invoice_number, i.quantity, i.unit_price
        FROM invoices v LEFT JOIN invoice_items i ON v.id = i.invoice_id''', conn)
    data['total'] = (data['quantity'] * data['unit_price']).fillna(0)
    return data.groupby('invoice_number', as_index=False)['total'].sum()


class ReportsWindow:
    def __init__(self, parent, conn):
        self.conn = conn
        self.win = tk.Toplevel(parent)
        self.win.title('Reports / Kimutatások')
        self.win.geometry('480x300')
        ttk.Label(self.win, text='Invoice Reports', font=('Arial', 20, 'bold')).pack(pady=20)
        for title, command in [('Products Sold Summary', self.products_sold),
                               ('Best-Selling Products', self.best_selling),
                               ('Highest-Value Invoices', self.highest_invoices)]:
            ttk.Button(self.win, text=title, command=command).pack(fill='x', padx=55, pady=8)
        ttk.Button(self.win, text='Close', command=self.win.destroy).pack(pady=10)

    def products_sold(self):
        self.show_report('Products Sold Summary', lambda: product_summary(self.conn).sort_values('name'), 'quantity')

    def best_selling(self):
        self.show_report('Best-Selling Products', lambda: product_summary(self.conn).sort_values('quantity', ascending=False).head(10), 'quantity')

    def highest_invoices(self):
        self.show_report('Highest-Value Invoices', lambda: invoice_summary(self.conn).sort_values('total', ascending=False).head(10), 'total')

    def show_report(self, title, load, metric):
        try:
            data = load()
        except Exception as exc:
            messagebox.showerror('Report error', str(exc), parent=self.win)
            return
        win = tk.Toplevel(self.win)
        win.title(title)
        win.geometry('950x750')
        ttk.Label(win, text=title, font=('Arial', 18, 'bold')).pack(pady=10)
        ttk.Label(win, text='All invoice statuses included; amounts exclude tax.' if metric == 'total' else 'Quantities on issued, paid and overdue invoices; drafts excluded.').pack()
        if data.empty:
            ttk.Label(win, text='No data available.').pack(pady=30)
            return
        labels = (data['name'] + ' (' + data['sku'] + ')') if metric == 'quantity' else data['invoice_number']
        unit = 'Units' if metric == 'quantity' else 'Amount (Ft)'
        frame = ttk.Frame(win)
        frame.pack(fill='x', padx=15, pady=10)
        tree = ttk.Treeview(frame, columns=('label', 'value'), show='headings', height=6)
        tree.heading('label', text='Product' if metric == 'quantity' else 'Invoice')
        tree.heading('value', text=unit)
        tree.column('label', width=400)
        tree.column('value', anchor='e', width=160)
        scroll = ttk.Scrollbar(frame, orient='vertical', command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        tree.pack(fill='x', expand=True)
        for label, value in zip(labels, data[metric]):
            tree.insert('', 'end', values=(label, f'{value:,.0f}' if metric == 'quantity' else f'{value:,.2f}'))
        fig = Figure(figsize=(8, 4), dpi=100, layout='constrained')
        ax = fig.add_subplot(111)
        # Horizontal bars keep long product names readable in every report.
        values = data[metric].tolist()
        positions = list(range(len(labels)))
        bars = ax.barh(positions, values, color='#39769A', height=0.65)
        ax.set_yticks(positions, labels=labels.tolist())
        ax.invert_yaxis()
        ax.set_xlabel(unit, labelpad=8)
        ax.xaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
        if metric == 'quantity':
            ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=8))
        else:
            ax.xaxis.set_major_locator(MaxNLocator(nbins=6))
        ax.set_axisbelow(True)
        ax.grid(axis='x', color='#DCE3E8', linewidth=0.8)
        for side in ('top', 'right', 'left'):
            ax.spines[side].set_visible(False)
        ax.spines['bottom'].set_color('#B8C4CC')
        ax.tick_params(axis='both', labelsize=9, length=0, pad=6)
        value_labels = [f'{v:,.0f}' if metric == 'quantity' else f'{v:,.2f} Ft' for v in values]
        ax.bar_label(bars, labels=value_labels, padding=5, fontsize=9, color='#263746')
        low = min(0, min(values))
        high = max(0, max(values))
        span = high - low or 1
        ax.set_xlim(low - (span * 0.25 if low < 0 else 0), high + span * 0.30)
        canvas = FigureCanvasTkAgg(fig, master=win)
        canvas.draw()
        canvas.get_tk_widget().pack(fill='both', expand=True, padx=10, pady=10)
        ttk.Button(win, text='Close', command=win.destroy).pack(pady=5)
