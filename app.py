import os
import tkinter as tk
from tkinter import ttk

from src.config import APP_TITLE
from src.theme import Theme
from src.db.oltp_schema import ensure_oltp_ready
from src.ui.ui_tabs import build_all_tabs


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1200x720")
        self.minsize(980, 620)

        self.theme = Theme("light")
        self.configure(bg=self.theme.app_bg)

        ensure_oltp_ready()

        self.topbar = tk.Frame(self, bg=self.theme.app_bg)
        self.topbar.pack(fill="x", padx=12, pady=(12, 0))

        self.title_lbl = tk.Label(
            self.topbar,
            text=APP_TITLE,
            font=("Segoe UI", 16, "bold"),
            fg=self.theme.text,
            bg=self.theme.app_bg
        )
        self.title_lbl.pack(side="left")

        self.mode_var = tk.BooleanVar(value=False)
        self.mode_btn = ttk.Checkbutton(
            self.topbar,
            text="Dark mode",
            variable=self.mode_var,
            command=self.toggle_theme
        )
        self.mode_btn.pack(side="right")

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=12)

        self.tab_oltp = ttk.Frame(self.notebook)
        self.tab_etl = ttk.Frame(self.notebook)
        self.tab_olap = ttk.Frame(self.notebook)
        self.tab_author = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_oltp, text="OLTP (CRUD)")
        self.notebook.add(self.tab_etl, text="ETL - DWH")
        self.notebook.add(self.tab_olap, text="OLAP / Графіки / Рейтинги")
        self.notebook.add(self.tab_author, text="Розробник")

        build_all_tabs(self)

        self.apply_theme_everywhere()

    def toggle_theme(self):
        self.theme.set("dark" if self.mode_var.get() else "light")
        self.apply_theme_everywhere()

    def apply_theme_everywhere(self):

        self.configure(bg=self.theme.app_bg)
        self.topbar.configure(bg=self.theme.app_bg)
        self.title_lbl.configure(bg=self.theme.app_bg, fg=self.theme.text)

        if hasattr(self, "_apply_theme_hook") and callable(self._apply_theme_hook):
            self._apply_theme_hook()


if __name__ == "__main__":
    App().mainloop()
