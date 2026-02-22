
REPORT_SQL = {
    "r1": """
        SELECT d."Рік" AS Рік, d."Місяць" AS Місяць,
               COUNT(*) AS КількістьПоїздок,
               ROUND(SUM(f.вартість), 2) AS Виручка
        FROM fact_trips f
        JOIN dim_date d ON f.DateKey = d.DateKey
        GROUP BY d."Рік", d."Місяць"
        ORDER BY d."Рік", d."Місяць"
    """,
    "r2": """
        SELECT s."Статус" AS Статус,
               COUNT(*) AS Кількість
        FROM fact_trips f
        JOIN dim_status s ON f.StatusKey = s.StatusKey
        GROUP BY s."Статус"
        ORDER BY Кількість DESC
    """,
    "r3": """
        SELECT c."ТипАвто" AS ТипАвто,
               ROUND(AVG(f.відстань), 2) AS СередняВідстань,
               ROUND(AVG(f.вартість), 2) AS СередняВартість
        FROM fact_trips f
        JOIN dim_car c ON f.CarKey = c.CarKey
        GROUP BY c."ТипАвто"
        ORDER BY СередняВідстань DESC
    """,
    "r4": """
        SELECT dr.DriverID AS Водій,
               COUNT(*) AS КількістьПоїздок,
               ROUND(SUM(f.вартість), 2) AS Виручка
        FROM fact_trips f
        JOIN dim_driver dr ON f.DriverKey = dr.DriverKey
        GROUP BY dr.DriverID
        ORDER BY Виручка DESC
    """,
    "r5": """
        SELECT lf."Локація" AS Звідки,
               lt."Локація" AS Куди,
               COUNT(*) AS КількістьПоїздок,
               ROUND(SUM(f.вартість), 2) AS Виручка
        FROM fact_trips f
        JOIN dim_location lf ON f.FromLocationKey = lf.LocationKey
        JOIN dim_location lt ON f.ToLocationKey = lt.LocationKey
        GROUP BY Звідки, Куди
        ORDER BY КількістьПоїздок DESC
        LIMIT 20
    """,
    "rank1": """
        WITH base AS (
            SELECT dr.DriverID AS DriverID,
                   ROUND(SUM(f.вартість), 2) AS TotalCost
            FROM fact_trips f
            JOIN dim_driver dr ON f.DriverKey = dr.DriverKey
            GROUP BY dr.DriverID
        )
        SELECT 'ТОП' AS Рейтинг, DriverID AS Водій, TotalCost AS Виручка
        FROM (SELECT DriverID, TotalCost FROM base ORDER BY TotalCost DESC LIMIT 10)
        UNION ALL
        SELECT 'АНТИ-ТОП' AS Рейтинг, DriverID AS Водій, TotalCost AS Виручка
        FROM (SELECT DriverID, TotalCost FROM base ORDER BY TotalCost ASC LIMIT 10)
    """,
    "rank2": """
        WITH base AS (
            SELECT c.CarID AS CarID, c."ТипАвто" AS ТипАвто,
                   ROUND(SUM(f.відстань), 2) AS TotalDistance
            FROM fact_trips f
            JOIN dim_car c ON f.CarKey = c.CarKey
            GROUP BY c.CarID, c."ТипАвто"
        )
        SELECT 'ТОП' AS Рейтинг, CarID AS Авто, ТипАвто, TotalDistance AS ЗагальнаВідстань
        FROM (SELECT CarID, ТипАвто, TotalDistance FROM base ORDER BY TotalDistance DESC LIMIT 10)
        UNION ALL
        SELECT 'АНТИ-ТОП' AS Рейтинг, CarID AS Авто, ТипАвто, TotalDistance AS ЗагальнаВідстань
        FROM (SELECT CarID, ТипАвто, TotalDistance FROM base ORDER BY TotalDistance ASC LIMIT 10)
    """,
    "rank3": """
        WITH base AS (
            SELECT lf."Локація" AS FromLoc,
                   lt."Локація" AS ToLoc,
                   COUNT(*) AS TripsCount
            FROM fact_trips f
            JOIN dim_location lf ON f.FromLocationKey = lf.LocationKey
            JOIN dim_location lt ON f.ToLocationKey = lt.LocationKey
            GROUP BY FromLoc, ToLoc
        )
        SELECT 'ТОП' AS Рейтинг, FromLoc AS Звідки, ToLoc AS Куди, TripsCount AS КількістьПоїздок
        FROM (SELECT FromLoc, ToLoc, TripsCount FROM base ORDER BY TripsCount DESC LIMIT 10)
        UNION ALL
        SELECT 'АНТИ-ТОП' AS Рейтинг, FromLoc AS Звідки, ToLoc AS Куди, TripsCount AS КількістьПоїздок
        FROM (SELECT FromLoc, ToLoc, TripsCount FROM base ORDER BY TripsCount ASC LIMIT 10)
    """,
}


def get_report_sql(code: str) -> str:
    return REPORT_SQL.get(code, "")