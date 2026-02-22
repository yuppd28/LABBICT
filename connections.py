import sqlite3
from src.config import OLTP_DB, DWH_DB


def connect_oltp():
    return sqlite3.connect(OLTP_DB)


def connect_dwh():
    return sqlite3.connect(DWH_DB)

