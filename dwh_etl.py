import os
import pandas as pd
from tkinter import messagebox

from src.config import DWH_DB
from src.db.connections import connect_oltp, connect_dwh


def run_etl(etl_log=None):
    if etl_log:
        etl_log.insert("end", "ETL старт...\n")
        etl_log.see("end")

    try:
        conn_oltp = connect_oltp()
        oltp = pd.read_sql("SELECT * FROM trips_oltp", conn_oltp)
        conn_oltp.close()
    except Exception as e:
        messagebox.showerror("ETL", f"Помилка читання OLTP:\n{e}")
        return False

    if len(oltp) < 500:
        messagebox.showerror("ETL", f"У OLTP менше 500 записів: {len(oltp)}")
        return False

    dim_date = pd.DataFrame({"FullDate": pd.to_datetime(oltp["Дата"], errors="coerce")}).dropna()
    dim_date = dim_date.drop_duplicates().sort_values("FullDate").reset_index(drop=True)
    dim_date["DateKey"] = dim_date.index + 1
    dim_date["Рік"] = dim_date["FullDate"].dt.year
    dim_date["Місяць"] = dim_date["FullDate"].dt.month
    dim_date["День"] = dim_date["FullDate"].dt.day

    time_series = pd.to_datetime(oltp["час"], format="%H:%M:%S", errors="coerce")
    dim_time = pd.DataFrame({"ПовнийЧас": time_series.dt.time.astype(str)}).dropna()
    dim_time = dim_time.drop_duplicates().sort_values("ПовнийЧас").reset_index(drop=True)
    dim_time["TimeKey"] = dim_time.index + 1
    dim_time["Година"] = pd.to_datetime(dim_time["ПовнийЧас"], format="%H:%M:%S", errors="coerce").dt.hour

    def part_of_day(h):
        if h is None:
            return "Невідомо"
        if 0 <= h <= 5:
            return "Ніч"
        if 6 <= h <= 11:
            return "Ранок"
        if 12 <= h <= 17:
            return "День"
        return "Вечір"

    dim_time["ЧастинаДоби"] = dim_time["Година"].apply(
        lambda x: part_of_day(int(x)) if pd.notna(x) else "Невідомо"
    )

    dim_driver = oltp[["водій"]].drop_duplicates().reset_index(drop=True)
    dim_driver["DriverKey"] = dim_driver.index + 1
    dim_driver = dim_driver.rename(columns={"водій": "DriverID"})

    dim_car = oltp[["авто", "тип авто"]].drop_duplicates().reset_index(drop=True)
    dim_car["CarKey"] = dim_car.index + 1
    dim_car = dim_car.rename(columns={"авто": "CarID", "тип авто": "ТипАвто"})

    dim_status = oltp[["статус"]].drop_duplicates().reset_index(drop=True)
    dim_status["StatusKey"] = dim_status.index + 1
    dim_status = dim_status.rename(columns={"статус": "Статус"})

    dim_loc = pd.Series(pd.concat([oltp["звідки"], oltp["куди"]]).unique(), name="Локація").to_frame()
    dim_loc = dim_loc.dropna().reset_index(drop=True)
    dim_loc["LocationKey"] = dim_loc.index + 1

    work = oltp.copy()
    work["FullDate"] = pd.to_datetime(work["Дата"], errors="coerce")
    work["ПовнийЧас"] = work["час"].astype(str)

    work = work.merge(dim_date[["DateKey", "FullDate"]], on="FullDate", how="left")
    work = work.merge(dim_time[["TimeKey", "ПовнийЧас"]], on="ПовнийЧас", how="left")
    work = work.merge(dim_driver, left_on="водій", right_on="DriverID", how="left")
    work = work.merge(dim_car, left_on=["авто", "тип авто"], right_on=["CarID", "ТипАвто"], how="left")
    work = work.merge(dim_status, left_on="статус", right_on="Статус", how="left")

    work = work.merge(dim_loc, left_on="звідки", right_on="Локація", how="left") \
               .rename(columns={"LocationKey": "FromLocationKey"})

    work = work.merge(dim_loc, left_on="куди", right_on="Локація", how="left", suffixes=("", "_to")) \
               .rename(columns={"LocationKey": "ToLocationKey"})

    work["відстань"] = pd.to_numeric(work["відстань"], errors="coerce")
    work["вартість"] = pd.to_numeric(work["вартість"], errors="coerce")

    fact = work[[
        "DateKey", "TimeKey", "DriverKey", "CarKey", "StatusKey",
        "FromLocationKey", "ToLocationKey", "відстань", "вартість"
    ]].dropna().copy()

    if len(fact) < 500:
        messagebox.showerror("ETL", f"У fact_trips після обробки <500: {len(fact)}")
        return False

    # ---------- SAVE DWH ----------
    try:
        os.makedirs(os.path.dirname(DWH_DB), exist_ok=True)

        conn = connect_dwh()
        dim_date.to_sql("dim_date", conn, if_exists="replace", index=False)
        dim_time.to_sql("dim_time", conn, if_exists="replace", index=False)
        dim_driver.to_sql("dim_driver", conn, if_exists="replace", index=False)
        dim_car.to_sql("dim_car", conn, if_exists="replace", index=False)
        dim_status.to_sql("dim_status", conn, if_exists="replace", index=False)
        dim_loc.to_sql("dim_location", conn, if_exists="replace", index=False)
        fact.to_sql("fact_trips", conn, if_exists="replace", index=False)
        conn.close()
    except Exception as e:
        messagebox.showerror("ETL", f"Помилка запису в DWH:\n{e}")
        return False

    if etl_log:
        etl_log.insert("end", f"ETL завершено. fact_trips: {len(fact)} записів\n")
        etl_log.see("end")

    messagebox.showinfo("ETL", f"Готово\nDWH: {DWH_DB}\nЗаписів fact_trips: {len(fact)}")
    return True


def check_dwh():
    if not os.path.exists(DWH_DB):
        messagebox.showinfo("DWH", "DWH ще не створена. Запустіть ETL.")
        return

    try:
        conn = connect_dwh()
        tabs = pd.read_sql("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name", conn)["name"].tolist()
        counts = {}
        for t in tabs:
            counts[t] = pd.read_sql(f"SELECT COUNT(*) as c FROM {t}", conn)["c"][0]
        conn.close()
        msg = "Таблиці DWH:\n" + "\n".join([f"- {k}: {v}" for k, v in counts.items()])
        messagebox.showinfo("DWH", msg)
    except Exception as e:
        messagebox.showerror("DWH", f"Помилка:\n{e}")