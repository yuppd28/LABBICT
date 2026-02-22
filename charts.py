import pandas as pd
import matplotlib.pyplot as plt


def build_figure(code: str, conn):
    if code == "c1":
        df = pd.read_sql("""
            SELECT d."Рік" AS Year, d."Місяць" AS Month, SUM(f.вартість) AS TotalCost
            FROM fact_trips f
            JOIN dim_date d ON f.DateKey=d.DateKey
            GROUP BY d."Рік", d."Місяць"
            ORDER BY d."Рік", d."Місяць"
        """, conn)
        x = df.apply(lambda r: f"{int(r['Year'])}-{int(r['Month']):02d}", axis=1)
        y = df["TotalCost"]

        fig = plt.Figure(figsize=(7.6, 3.2))
        ax = fig.add_subplot(111)
        ax.plot(x, y)
        ax.set_title("Виручка за місяцями")
        ax.set_xlabel("Місяць")
        ax.set_ylabel("Виручка (сума)")
        ax.tick_params(axis="x", rotation=45)
        return fig

    if code == "c2":
        df = pd.read_sql("""
            SELECT d."Рік" AS Year, d."Місяць" AS Month, COUNT(*) AS TripsCount
            FROM fact_trips f
            JOIN dim_date d ON f.DateKey=d.DateKey
            GROUP BY d."Рік", d."Місяць"
            ORDER BY d."Рік", d."Місяць"
        """, conn)
        x = df.apply(lambda r: f"{int(r['Year'])}-{int(r['Month']):02d}", axis=1)
        y = df["TripsCount"]

        fig = plt.Figure(figsize=(7.6, 3.2))
        ax = fig.add_subplot(111)
        ax.plot(x, y)
        ax.set_title("Кількість поїздок за місяцями")
        ax.set_xlabel("Місяць")
        ax.set_ylabel("Кількість поїздок")
        ax.tick_params(axis="x", rotation=45)
        return fig

    if code == "c3":
        df = pd.read_sql("""
            SELECT d."Рік" AS Year, d."Місяць" AS Month, AVG(f.відстань) AS AvgDistance
            FROM fact_trips f
            JOIN dim_date d ON f.DateKey=d.DateKey
            GROUP BY d."Рік", d."Місяць"
            ORDER BY d."Рік", d."Місяць"
        """, conn)
        x = df.apply(lambda r: f"{int(r['Year'])}-{int(r['Month']):02d}", axis=1)
        y = df["AvgDistance"]

        fig = plt.Figure(figsize=(7.6, 3.2))
        ax = fig.add_subplot(111)
        ax.bar(x, y)
        ax.set_title("Середня відстань за місяцями")
        ax.set_xlabel("Місяць")
        ax.set_ylabel("Середня відстань")
        ax.tick_params(axis="x", rotation=45)
        return fig

    if code == "c4":
        df = pd.read_sql("""
            SELECT s."Статус" AS StatusName, COUNT(*) AS TripsCount
            FROM fact_trips f
            JOIN dim_status s ON f.StatusKey=s.StatusKey
            GROUP BY s."Статус"
        """, conn)
        fig = plt.Figure(figsize=(7.6, 3.2))
        ax = fig.add_subplot(111)
        ax.pie(df["TripsCount"], labels=df["StatusName"], autopct="%1.1f%%")
        ax.set_title("Частка поїздок за статусами")
        return fig

    if code == "c5":
        df = pd.read_sql("""
            SELECT dr.DriverID AS DriverID, SUM(f.вартість) AS TotalCost
            FROM fact_trips f
            JOIN dim_driver dr ON f.DriverKey=dr.DriverKey
            GROUP BY dr.DriverID
            ORDER BY TotalCost DESC
            LIMIT 10
        """, conn)
        fig = plt.Figure(figsize=(7.6, 3.2))
        ax = fig.add_subplot(111)
        ax.bar(df["DriverID"], df["TotalCost"])
        ax.set_title("Топ-10 водіїв за виручкою")
        ax.set_xlabel("Водій")
        ax.set_ylabel("Виручка (сума)")
        ax.tick_params(axis="x", rotation=45)
        return fig

    if code == "c6":
        df = pd.read_sql("""
            SELECT c."ТипАвто" AS CarType, SUM(f.вартість) AS TotalCost
            FROM fact_trips f
            JOIN dim_car c ON f.CarKey=c.CarKey
            GROUP BY c."ТипАвто"
            ORDER BY TotalCost DESC
        """, conn)
        fig = plt.Figure(figsize=(7.6, 3.2))
        ax = fig.add_subplot(111)
        ax.bar(df["CarType"], df["TotalCost"])
        ax.set_title("Виручка за типами авто")
        ax.set_xlabel("Тип авто")
        ax.set_ylabel("Виручка (сума)")
        return fig

    return None
