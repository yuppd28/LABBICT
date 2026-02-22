import os
import sqlite3
from datetime import datetime, timedelta

import pandas as pd
import numpy as np
from tkinter import messagebox

from src.config import OLTP_DB, CSV_PATH


def ensure_oltp_ready():
    conn = sqlite3.connect(OLTP_DB)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS trips_oltp(
            Дата TEXT,
            час TEXT,
            авто TEXT,
            "тип авто" TEXT,
            водій TEXT,
            звідки TEXT,
            куди TEXT,
            відстань REAL,
            вартість REAL,
            статус TEXT
        )
    """)
    conn.commit()

    cur.execute("SELECT COUNT(*) FROM trips_oltp")
    count = cur.fetchone()[0]
    conn.close()

    if count >= 500:
        return

    if not os.path.exists(CSV_PATH):
        messagebox.showwarning(
            "OLTP init",
            f"Не знайдено CSV:\n{CSV_PATH}\n"
            f"OLTP таблиця створена, але порожня.\n"
            f"Додайте дані вручну через CRUD або покладіть CSV у вказаний шлях."
        )
        return

    try:
        df = pd.read_csv(CSV_PATH)
    except Exception as e:
        messagebox.showerror("OLTP init", f"Не вдалося прочитати CSV:\n{e}")
        return

    if "trip_distance" not in df.columns or "fare_amount" not in df.columns:
        messagebox.showerror(
            "OLTP init",
            "У CSV мають бути колонки 'trip_distance' і 'fare_amount'.\n"
            f"Знайдені: {list(df.columns)}"
        )
        return

    rng = np.random.default_rng(42)

    start_dt = datetime(2025, 9, 1, 0, 0, 0)
    end_dt = datetime(2026, 2, 28, 23, 59, 0)
    total_seconds = int((end_dt - start_dt).total_seconds())
    rand_seconds = rng.integers(0, total_seconds, size=len(df))
    pickup_dt = [start_dt + timedelta(seconds=int(s)) for s in rand_seconds]

    oltp = pd.DataFrame()
    oltp["Дата"] = [d.date().isoformat() for d in pickup_dt]
    oltp["час"] = [d.time().replace(microsecond=0).isoformat() for d in pickup_dt]

    cars = [f"CAR_{i:03d}" for i in range(1, 51)]
    drivers = [f"DRIVER_{i:03d}" for i in range(1, 21)]
    car_types = ["Седан", "Позашляховик", "Мінівен", "Електро"]
    zones = [f"ЗОНА_{i:02d}" for i in range(1, 21)]

    oltp["авто"] = rng.choice(cars, size=len(df))
    oltp["тип авто"] = rng.choice(car_types, size=len(df), p=[0.55, 0.25, 0.15, 0.05])
    oltp["водій"] = rng.choice(drivers, size=len(df))
    oltp["звідки"] = rng.choice(zones, size=len(df))
    oltp["куди"] = rng.choice(zones, size=len(df))

    oltp["відстань"] = pd.to_numeric(df["trip_distance"], errors="coerce")
    oltp["вартість"] = pd.to_numeric(df["fare_amount"], errors="coerce")

    u = rng.random(len(df))
    oltp["статус"] = np.where(u < 0.03, "Скасовано", np.where(u < 0.15, "Затримано", "Виконано"))

    oltp = oltp.dropna(subset=["відстань", "вартість"])
    oltp = oltp[(oltp["відстань"] >= 0) & (oltp["вартість"] >= 0)].copy()

    if len(oltp) < 500:
        reps = int(np.ceil(500 / max(len(oltp), 1)))
        oltp = pd.concat([oltp] * reps, ignore_index=True)
        oltp = oltp.sample(n=700, random_state=42).reset_index(drop=True)

    conn = sqlite3.connect(OLTP_DB)
    oltp.to_sql("trips_oltp", conn, if_exists="replace", index=False)
    conn.close()
