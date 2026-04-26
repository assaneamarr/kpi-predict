"""
app/database.py
Connexion SQLite partagée entre toutes les pages.
"""

import sqlite3
import pandas as pd
import streamlit as st
from pathlib import Path

DB_PATH = Path(r"C:\Users\assan\Desktop\streamlit_app\data\kpi_predict.db")


@st.cache_data
def load_historique():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM kpi_historique ORDER BY date", conn, parse_dates=["date"])
    conn.close()
    return df


@st.cache_data
def load_predictions():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM kpi_predictions ORDER BY date", conn, parse_dates=["date"])
    conn.close()
    return df


@st.cache_data
def load_anomalies():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM kpi_anomalies ORDER BY date DESC", conn, parse_dates=["date"])
    conn.close()
    return df


@st.cache_data
def load_alertes():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM kpi_alertes ORDER BY date DESC", conn, parse_dates=["date"])
    conn.close()
    return df


def load_all():
    return (
        load_historique(),
        load_predictions(),
        load_anomalies(),
        load_alertes()
    )
