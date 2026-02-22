import os
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import pandas as pd
from PIL import Image, ImageTk, ImageDraw
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from src.config import OLTP_DB, DWH_DB
from src.db.connections import connect_oltp, connect_dwh
from src.db.dwh_etl import run_etl, check_dwh
from src.olap.queries import get_report_sql
from src.olap.charts import build_figure


def make_modern_button(app, parent, text, command, kind="primary"):
    btn = tk.Label(parent, text=text, cursor="hand2", padx=14, pady=10, font=("Segoe UI", 10, "bold"))
    btn._kind = kind
    btn._command = command

    def on_enter(_):
        if kind == "primary":
            btn.configure(bg=app.theme.button_hover, fg=app.theme.button_fg)
        else:
            btn.configure(bg=app.theme.border, fg=app.theme.text)

    def on_leave(_):
        if kind == "primary":
            btn.configure(bg=app.theme.button_bg, fg=app.theme.button_fg)
        else:
            btn.configure(bg=app.theme.ghost_bg, fg=app.theme.text)

    btn.bind("<Button-1>", lambda e: command())
    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)

    if kind == "primary":
        btn.configure(bg=app.theme.button_bg, fg=app.theme.button_fg)
    else:
        btn.configure(bg=app.theme.ghost_bg, fg=app.theme.text)
    return btn


def show_df_in_tree(tree: ttk.Treeview, df: pd.DataFrame):
    tree.delete(*tree.get_children())
    tree["columns"] = list(df.columns)
    for c in df.columns:
        tree.heading(c, text=c)
        tree.column(c, width=160, anchor="center")
    for _, r in df.iterrows():
        tree.insert("", tk.END, values=list(r))


def build_all_tabs(app):
    theme_widgets = {}

    oltp_root = tk.Frame(app.tab_oltp, bg=app.theme.app_bg)
    oltp_root.pack(fill="both", expand=True)
    theme_widgets["oltp_root"] = oltp_root

    toolbar = tk.Frame(oltp_root, bg=app.theme.app_bg)
    toolbar.pack(fill="x", pady=10)
    theme_widgets["oltp_toolbar"] = toolbar

    info = tk.Label(
        toolbar,
        text=f"OLTP DB: {OLTP_DB}",
        bg=app.theme.app_bg,
        fg=app.theme.subtext,
        font=("Segoe UI", 10)
    )
    info.pack(side="right")
    theme_widgets["oltp_info"] = info

    cols = ("rowid", "Дата", "час", "авто", "тип авто", "водій", "звідки", "куди", "відстань", "вартість", "статус")
    wrap = tk.Frame(oltp_root, bg=app.theme.app_bg)
    wrap.pack(fill="both", expand=True, padx=6, pady=6)
    theme_widgets["oltp_wrap"] = wrap

    tree = ttk.Treeview(wrap, columns=cols, show="headings")
    vsb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
    hsb = ttk.Scrollbar(wrap, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

    tree.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")
    hsb.grid(row=1, column=0, sticky="ew")
    wrap.grid_rowconfigure(0, weight=1)
    wrap.grid_columnconfigure(0, weight=1)

    for c in cols:
        tree.heading(c, text=c)
        tree.column(c, width=110, anchor="center")

    status_lbl = tk.Label(oltp_root, text="Готово", bg=app.theme.app_bg, fg=app.theme.subtext, font=("Segoe UI", 10))
    status_lbl.pack(fill="x", padx=10, pady=(0, 8))
    theme_widgets["oltp_status"] = status_lbl

    def load_oltp():
        try:
            conn = connect_oltp()
            df = pd.read_sql("SELECT rowid, * FROM trips_oltp ORDER BY rowid DESC LIMIT 2000", conn)
            conn.close()
        except Exception as e:
            messagebox.showerror("OLTP", f"Помилка читання OLTP:\n{e}")
            return

        tree.delete(*tree.get_children())
        for _, row in df.iterrows():
            tree.insert("", tk.END, values=list(row))
        status_lbl.configure(text=f"Завантажено записів: {len(df)} (показано останні 2000)")

    def get_selected_rowid():
        sel = tree.selection()
        if not sel:
            return None
        values = tree.item(sel[0])["values"]
        return values[0] if values else None

    def trip_form_window(title: str, mode: str, initial=None):
        win = tk.Toplevel(app)
        win.title(title)
        win.geometry("520x460")
        win.grab_set()

        frame = tk.Frame(win, padx=14, pady=14)
        frame.pack(fill="both", expand=True)

        fields = ["Дата", "час", "авто", "тип авто", "водій", "звідки", "куди", "відстань", "вартість", "статус"]
        hints = {"Дата": "РРРР-ММ-ДД", "час": "ГГ:ХХ:СС", "статус": "Виконано / Затримано / Скасовано"}
        entries = {}

        for i, f in enumerate(fields):
            tk.Label(frame, text=f, font=("Segoe UI", 10, "bold")).grid(row=i, column=0, sticky="w", pady=6)
            e = tk.Entry(frame, width=34)
            e.grid(row=i, column=1, sticky="w", pady=6)
            if f in hints:
                tk.Label(frame, text=hints[f], fg="#6b7280").grid(row=i, column=2, sticky="w", padx=6)
            entries[f] = e

        if initial:
            for f in fields:
                val = initial.get(f, "")
                entries[f].insert(0, "" if val is None else str(val))
        else:
            now = datetime.now()
            entries["Дата"].insert(0, now.date().isoformat())
            entries["час"].insert(0, now.time().replace(microsecond=0).isoformat())
            entries["статус"].insert(0, "Виконано")

        def validate(vals):
            try:
                datetime.strptime(vals["Дата"], "%Y-%m-%d")
            except Exception:
                return False, "Дата має бути у форматі РРРР-ММ-ДД"
            try:
                datetime.strptime(vals["час"], "%H:%M:%S")
            except Exception:
                return False, "час має бути у форматі ГГ:ХХ:СС"
            try:
                float(vals["відстань"])
                float(vals["вартість"])
            except Exception:
                return False, "відстань і вартість мають бути числами"

            if vals["статус"] not in {"Виконано", "Затримано", "Скасовано"}:
                return False, "статус має бути Виконано / Затримано / Скасовано"

            if not vals["авто"] or not vals["водій"] or not vals["звідки"] or not vals["куди"]:
                return False, "авто/водій/звідки/куди не можуть бути порожні"

            return True, ""

        def save():
            vals = {f: entries[f].get().strip() for f in fields}
            ok, msg = validate(vals)
            if not ok:
                messagebox.showerror("Перевірка", msg)
                return

            try:
                conn = connect_oltp()
                if mode == "add":
                    conn.execute("""
                        INSERT INTO trips_oltp
                        (Дата, час, авто, "тип авто", водій, звідки, куди, відстань, вартість, статус)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        vals["Дата"], vals["час"], vals["авто"], vals["тип авто"], vals["водій"],
                        vals["звідки"], vals["куди"], float(vals["відстань"]), float(vals["вартість"]), vals["статус"]
                    ))
                else:
                    rowid = initial["rowid"]
                    conn.execute("""
                        UPDATE trips_oltp
                        SET Дата=?, час=?, авто=?, "тип авто"=?, водій=?, звідки=?, куди=?, відстань=?, вартість=?, статус=?
                        WHERE rowid=?
                    """, (
                        vals["Дата"], vals["час"], vals["авто"], vals["тип авто"], vals["водій"],
                        vals["звідки"], vals["куди"], float(vals["відстань"]), float(vals["вартість"]), vals["статус"],
                        rowid
                    ))
                conn.commit()
                conn.close()
            except Exception as e:
                messagebox.showerror("Збереження", f"Помилка:\n{e}")
                return

            win.destroy()
            load_oltp()

        btns = tk.Frame(frame)
        btns.grid(row=len(fields), column=0, columnspan=3, pady=14, sticky="w")
        tk.Button(btns, text="Зберегти", command=save, width=14).pack(side="left")
        tk.Button(btns, text="Скасувати", command=win.destroy, width=14).pack(side="left", padx=10)

    def add_trip():
        trip_form_window("Додати перевезення", "add")

    def edit_trip():
        rowid = get_selected_rowid()
        if rowid is None:
            messagebox.showinfo("Редагування", "Вибери запис у таблиці.")
            return
        conn = connect_oltp()
        df = pd.read_sql("SELECT rowid, * FROM trips_oltp WHERE rowid = ?", conn, params=(rowid,))
        conn.close()
        if df.empty:
            messagebox.showerror("Редагування", "Запис не знайдено.")
            return
        trip_form_window("Редагувати перевезення", "edit", initial=df.iloc[0].to_dict())

    def delete_trip():
        rowid = get_selected_rowid()
        if rowid is None:
            messagebox.showinfo("Видалення", "Виберіть запис у таблиці.")
            return
        if not messagebox.askyesno("Підтвердження", f"Видалити запис rowid={rowid}?"):
            return
        try:
            conn = connect_oltp()
            conn.execute("DELETE FROM trips_oltp WHERE rowid=?", (rowid,))
            conn.commit()
            conn.close()
            load_oltp()
        except Exception as e:
            messagebox.showerror("Видалення", f"Помилка:\n{e}")

    make_modern_button(app, toolbar, "Оновити", load_oltp).pack(side="left", padx=6)
    make_modern_button(app, toolbar, "Додати", add_trip).pack(side="left", padx=6)
    make_modern_button(app, toolbar, "Редагувати", edit_trip, kind="ghost").pack(side="left", padx=6)
    make_modern_button(app, toolbar, "Видалити", delete_trip, kind="ghost").pack(side="left", padx=6)

    load_oltp()

    # =========================
    # TAB ETL
    # =========================
    etl_root = tk.Frame(app.tab_etl, bg=app.theme.app_bg)
    etl_root.pack(fill="both", expand=True, padx=10, pady=10)
    theme_widgets["etl_root"] = etl_root

    etl_title = tk.Label(etl_root, text="ETL: OLTP → DWH (Star Schema)",
                         font=("Segoe UI", 16, "bold"), bg=app.theme.app_bg, fg=app.theme.text)
    etl_title.pack(anchor="w")
    theme_widgets["etl_title"] = etl_title

    etl_desc = tk.Label(etl_root, text="Натисніть кнопку нижче, щоб сформувати у DWH.",
                        font=("Segoe UI", 11), bg=app.theme.app_bg, fg=app.theme.subtext)
    etl_desc.pack(anchor="w", pady=(6, 14))
    theme_widgets["etl_desc"] = etl_desc

    btn_row = tk.Frame(etl_root, bg=app.theme.app_bg)
    btn_row.pack(anchor="w", pady=(0, 10))
    theme_widgets["etl_btn_row"] = btn_row

    etl_log = tk.Text(etl_root, height=18)
    etl_log.pack(fill="both", expand=True)
    etl_log.insert("end", "Лог ETL...\n")

    def run_etl_clicked():
        run_etl(etl_log=etl_log)

    make_modern_button(app, btn_row, "Запустити ETL - Оновити DWH", run_etl_clicked).pack(side="left")
    make_modern_button(app, btn_row, "Перевірити DWH", check_dwh, kind="ghost").pack(side="left", padx=10)

    olap_root = tk.Frame(app.tab_olap, bg=app.theme.app_bg)
    olap_root.pack(fill="both", expand=True)
    theme_widgets["olap_root"] = olap_root

    left = tk.Frame(olap_root, bg=app.theme.app_bg, padx=10, pady=10)
    right = tk.Frame(olap_root, bg=app.theme.app_bg, padx=10, pady=10)
    left.pack(side="left", fill="y")
    right.pack(side="right", fill="both", expand=True)
    theme_widgets["olap_left"] = left
    theme_widgets["olap_right"] = right

    tk.Label(left, text="OLAP: Звіти", font=("Segoe UI", 13, "bold"),
             bg=app.theme.app_bg, fg=app.theme.text).pack(anchor="w", pady=(0, 10))

    top = tk.Frame(right, bg=app.theme.app_bg)
    top.pack(fill="both", expand=True)
    theme_widgets["olap_top"] = top

    olap_tree = ttk.Treeview(top, show="headings")
    vsb2 = ttk.Scrollbar(top, orient="vertical", command=olap_tree.yview)
    hsb2 = ttk.Scrollbar(top, orient="horizontal", command=olap_tree.xview)
    olap_tree.configure(yscrollcommand=vsb2.set, xscrollcommand=hsb2.set)
    olap_tree.grid(row=0, column=0, sticky="nsew")
    vsb2.grid(row=0, column=1, sticky="ns")
    hsb2.grid(row=1, column=0, sticky="ew")
    top.grid_rowconfigure(0, weight=1)
    top.grid_columnconfigure(0, weight=1)

    chart_frame = tk.Frame(right, bg=app.theme.app_bg)
    chart_frame.pack(fill="both", expand=True, pady=(10, 0))
    theme_widgets["chart_frame"] = chart_frame

    hint = tk.Label(
        chart_frame,
        text="Порада: спочатку запустити ETL (вкладка ETL), потім звіти/графіки.",
        bg=app.theme.app_bg,
        fg=app.theme.subtext,
        font=("Segoe UI", 10)
    )
    hint.pack(anchor="w")
    theme_widgets["chart_hint"] = hint

    chart_canvas_holder = {"canvas": None}

    def require_dwh():
        if not os.path.exists(DWH_DB):
            messagebox.showinfo("OLAP", "DWH ще не створена. Перейдіть на вкладку ETL і натисніть 'Запустити ETL'.")
            return False
        return True

    def run_report(code: str):
        if not require_dwh():
            return
        sql = get_report_sql(code)
        if not sql:
            messagebox.showerror("OLAP", "Невідомий звіт.")
            return
        conn = connect_dwh()
        try:
            df = pd.read_sql(sql, conn)
            conn.close()
            show_df_in_tree(olap_tree, df)
        except Exception as e:
            conn.close()
            messagebox.showerror("OLAP", f"Помилка запиту:\n{e}")

    def render_figure(fig):
        # залишаємо hint як перший елемент
        for w in chart_frame.winfo_children()[1:]:
            w.destroy()
        canvas = FigureCanvasTkAgg(fig, master=chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
        chart_canvas_holder["canvas"] = canvas

    def draw_chart(code: str):
        if not require_dwh():
            return
        conn = connect_dwh()
        try:
            fig = build_figure(code, conn)
            conn.close()
            if fig is None:
                messagebox.showerror("Графіки", "Невідомий графік.")
                return
            render_figure(fig)
        except Exception as e:
            conn.close()
            messagebox.showerror("Графіки", f"Помилка побудови графіка:\n{e}")

    make_modern_button(app, left, "Звіт 1: Виручка по місяцях", lambda: run_report("r1")).pack(fill="x", pady=5)
    make_modern_button(app, left, "Звіт 2: К-сть по статусах", lambda: run_report("r2")).pack(fill="x", pady=5)
    make_modern_button(app, left, "Звіт 3: Середня відстань по типах авто", lambda: run_report("r3")).pack(fill="x", pady=5)
    make_modern_button(app, left, "Звіт 4: Виручка по водіях", lambda: run_report("r4")).pack(fill="x", pady=5)
    make_modern_button(app, left, "Звіт 5: Топ маршрутів (звідки → куди)", lambda: run_report("r5")).pack(fill="x", pady=5)

    tk.Label(left, text="Графіки (3+3)", font=("Segoe UI", 13, "bold"),
             bg=app.theme.app_bg, fg=app.theme.text).pack(anchor="w", pady=(18, 10))

    make_modern_button(app, left, "Лінійний: Виручка по місяцях", lambda: draw_chart("c1")).pack(fill="x", pady=5)
    make_modern_button(app, left, "Лінійний: Кількість поїздок по місяцях", lambda: draw_chart("c2")).pack(fill="x", pady=5)
    make_modern_button(app, left, "Стовпчики: Середня відстань по місяцях", lambda: draw_chart("c3")).pack(fill="x", pady=5)
    make_modern_button(app, left, "Кругова: Частка статусів", lambda: draw_chart("c4"), kind="ghost").pack(fill="x", pady=5)
    make_modern_button(app, left, "Стовпчики: Топ-10 водіїв (виручка)", lambda: draw_chart("c5"), kind="ghost").pack(fill="x", pady=5)
    make_modern_button(app, left, "Стовпчики: Виручка по типах авто", lambda: draw_chart("c6"), kind="ghost").pack(fill="x", pady=5)

    tk.Label(left, text="Рейтинги (3+)", font=("Segoe UI", 13, "bold"),
             bg=app.theme.app_bg, fg=app.theme.text).pack(anchor="w", pady=(18, 10))

    make_modern_button(app, left, "Рейтинг 1: Топ/анти-топ водії", lambda: run_report("rank1")).pack(fill="x", pady=5)
    make_modern_button(app, left, "Рейтинг 2: Топ/анти-топ авто", lambda: run_report("rank2")).pack(fill="x", pady=5)
    make_modern_button(app, left, "Рейтинг 3: Топ/анти-топ маршрутів", lambda: run_report("rank3")).pack(fill="x", pady=5)


    author_root = tk.Frame(app.tab_author, bg=app.theme.app_bg)
    author_root.pack(fill="both", expand=True)
    theme_widgets["author_root"] = author_root

    container = tk.Frame(author_root, bg=app.theme.app_bg)
    container.place(relx=0.5, rely=0.5, anchor="center")
    theme_widgets["author_container"] = container

    card = tk.Frame(container, bd=1, highlightthickness=1, highlightbackground=app.theme.border)
    card.pack()
    theme_widgets["author_card"] = card

    header = tk.Frame(card, height=120, bg=app.theme.header_bg)
    header.pack(fill="x")
    header.pack_propagate(False)
    theme_widgets["author_header"] = header

    header_title = tk.Label(header, text="Профіль розробника", font=("Segoe UI", 20, "bold"),
                            bg=app.theme.header_bg, fg="white")
    header_title.place(x=22, y=34)
    theme_widgets["header_title"] = header_title

    header_sub = tk.Label(header, text="Transport OLTP - DWH - OLAP System", font=("Segoe UI", 11),
                          bg=app.theme.header_bg, fg="white")
    header_sub.place(x=24, y=74)
    theme_widgets["header_sub"] = header_sub

    content = tk.Frame(card, bg=app.theme.card_bg)
    content.pack(fill="both", expand=True, padx=22, pady=22)
    theme_widgets["author_content"] = content

    left_a = tk.Frame(content, bg=app.theme.card_bg)
    left_a.grid(row=0, column=0, sticky="n")
    right_a = tk.Frame(content, bg=app.theme.card_bg)
    right_a.grid(row=0, column=1, padx=(18, 0), sticky="nw")
    theme_widgets["author_left"] = left_a
    theme_widgets["author_right"] = right_a

    avatar_size = 164
    author_img_holder = {"img": None}

    def circle_crop(img: Image.Image, size: int) -> Image.Image:
        img = img.convert("RGBA")
        img = img.resize((size, size))
        mask = Image.new("L", (size, size), 0)
        draw = ImageDraw.Draw(mask)
        draw.ellipse((0, 0, size, size), fill=255)
        out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        out.paste(img, (0, 0), mask)
        return out

    avatar_label = tk.Label(left_a, bd=0, highlightthickness=0, bg=app.theme.card_bg)
    avatar_label.pack(pady=(0, 12))
    theme_widgets["avatar_label"] = avatar_label

    def set_default_avatar():
        size = avatar_size
        img = Image.new("RGBA", (size, size), (79, 70, 229, 255))
        draw = ImageDraw.Draw(img)
        draw.ellipse((8, 8, size - 8, size - 8), outline=(255, 255, 255, 180), width=3)
        draw.text((size * 0.32, size * 0.30), "DK", fill=(255, 255, 255, 255))
        avatar = circle_crop(img, size)
        author_img_holder["img"] = ImageTk.PhotoImage(avatar)
        avatar_label.configure(image=author_img_holder["img"])

    def load_author_photo():
        file_path = filedialog.askopenfilename(
            title="Виберіть фото",
            filetypes=[("Image files", "*.jpg *.jpeg *.png")]
        )
        if not file_path:
            return
        try:
            img = Image.open(file_path)
            avatar = circle_crop(img, avatar_size)
            author_img_holder["img"] = ImageTk.PhotoImage(avatar)
            avatar_label.configure(image=author_img_holder["img"])
        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося відкрити фото:\n{e}")

    set_default_avatar()

    btn_upload = make_modern_button(app, left_a, "Завантажити фото", load_author_photo)
    btn_upload.pack(fill="x")
    theme_widgets["btn_upload"] = btn_upload

    btn_clear = make_modern_button(app, left_a, "Очистити", set_default_avatar, kind="ghost")
    btn_clear.pack(fill="x", pady=(10, 0))
    theme_widgets["btn_clear"] = btn_clear

    name_lbl = tk.Label(right_a, text="Клюшніченко Дарина Євгеніївна", font=("Segoe UI", 16, "bold"),
                        bg=app.theme.card_bg, fg=app.theme.text)
    name_lbl.pack(anchor="w")
    theme_widgets["name_lbl"] = name_lbl

    role_lbl = tk.Label(right_a, text="Розробник ПЗ • Аналітик даних", font=("Segoe UI", 11),
                        bg=app.theme.card_bg, fg=app.theme.subtext)
    role_lbl.pack(anchor="w", pady=(4, 10))
    theme_widgets["role_lbl"] = role_lbl

    chips = tk.Frame(right_a, bg=app.theme.card_bg)
    chips.pack(anchor="w", pady=(0, 14))
    theme_widgets["chips"] = chips

    chip1 = tk.Label(chips, text="Stack: Python + SQLite + Tkinter", padx=10, pady=6, font=("Segoe UI", 9),
                     bg=app.theme.ghost_bg, fg=app.theme.text)
    chip2 = tk.Label(chips, text="Предметна область: транспортні перевезення", padx=10, pady=6, font=("Segoe UI", 9),
                     bg=app.theme.ghost_bg, fg=app.theme.text)
    chip3 = tk.Label(chips, text="Модель: OLTP → DWH → OLAP", padx=10, pady=6, font=("Segoe UI", 9),
                     bg=app.theme.ghost_bg, fg=app.theme.text)
    chip1.grid(row=0, column=0, padx=(0, 8), pady=(0, 8), sticky="w")
    chip2.grid(row=0, column=1, padx=(0, 8), pady=(0, 8), sticky="w")
    chip3.grid(row=1, column=0, padx=(0, 8), pady=(0, 0), sticky="w")
    theme_widgets["chip1"] = chip1
    theme_widgets["chip2"] = chip2
    theme_widgets["chip3"] = chip3

    about_title = tk.Label(right_a, text="Опис", font=("Segoe UI", 12, "bold"),
                           bg=app.theme.card_bg, fg=app.theme.text)
    about_title.pack(anchor="w")
    theme_widgets["about_title"] = about_title

    about_txt = tk.Label(
        right_a,
        text=("Програма зберігає оперативні записи у OLTP, формує DWH (схема «зірка») та\n"
              "виконує OLAP-звіти, графіки і рейтинги для аналізу транспортних перевезень."),
        font=("Segoe UI", 10),
        justify="left",
        bg=app.theme.card_bg,
        fg=app.theme.subtext
    )
    about_txt.pack(anchor="w", pady=(6, 0))
    theme_widgets["about_txt"] = about_txt

    footer = tk.Frame(card, height=1, bg=app.theme.border)
    footer.pack(fill="x")
    theme_widgets["author_footer"] = footer

    def apply_theme_hook():
        oltp_root.configure(bg=app.theme.app_bg)
        toolbar.configure(bg=app.theme.app_bg)
        wrap.configure(bg=app.theme.app_bg)
        status_lbl.configure(bg=app.theme.app_bg, fg=app.theme.subtext)
        info.configure(bg=app.theme.app_bg, fg=app.theme.subtext)

        etl_root.configure(bg=app.theme.app_bg)
        etl_title.configure(bg=app.theme.app_bg, fg=app.theme.text)
        etl_desc.configure(bg=app.theme.app_bg, fg=app.theme.subtext)
        btn_row.configure(bg=app.theme.app_bg)

        olap_root.configure(bg=app.theme.app_bg)
        left.configure(bg=app.theme.app_bg)
        right.configure(bg=app.theme.app_bg)
        top.configure(bg=app.theme.app_bg)
        chart_frame.configure(bg=app.theme.app_bg)
        theme_widgets["chart_hint"].configure(bg=app.theme.app_bg, fg=app.theme.subtext)

        author_root.configure(bg=app.theme.app_bg)
        container.configure(bg=app.theme.app_bg)
        card.configure(highlightbackground=app.theme.border, highlightcolor=app.theme.border, bg=app.theme.card_bg)
        header.configure(bg=app.theme.header_bg)
        header_title.configure(bg=app.theme.header_bg)
        header_sub.configure(bg=app.theme.header_bg)

        content.configure(bg=app.theme.card_bg)
        left_a.configure(bg=app.theme.card_bg)
        right_a.configure(bg=app.theme.card_bg)
        avatar_label.configure(bg=app.theme.card_bg)

        name_lbl.configure(bg=app.theme.card_bg, fg=app.theme.text)
        role_lbl.configure(bg=app.theme.card_bg, fg=app.theme.subtext)
        chips.configure(bg=app.theme.card_bg)
        for chip in [chip1, chip2, chip3]:
            chip.configure(bg=app.theme.ghost_bg, fg=app.theme.text)
        about_title.configure(bg=app.theme.card_bg, fg=app.theme.text)
        about_txt.configure(bg=app.theme.card_bg, fg=app.theme.subtext)
        footer.configure(bg=app.theme.border)

    app._apply_theme_hook = apply_theme_hook