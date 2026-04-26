"""
app/pages/3_Alertes.py
Page Alertes — Surveillance KPI
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from database import load_all

st.set_page_config(page_title="Alertes", page_icon="🔔", layout="wide")

st.markdown("""
<style>
    div[data-testid="metric-container"] {
        background: #0F1720;
        border: 1px solid rgba(0,200,224,0.15);
        border-radius: 12px;
        padding: 16px 20px;
    }
</style>
""", unsafe_allow_html=True)

historique, predictions, anomalies, alertes = load_all()

# ── Sidebar ───────────────────────────────────────────────────────────────────
st.sidebar.title("🔔 Alertes")
station = st.sidebar.selectbox(
    "📍 Station",
    ["Toutes"] + sorted(historique["station"].unique().tolist())
)
severite = st.sidebar.multiselect(
    "🚦 Sévérité",
    ["CRITIQUE", "WARNING"],
    default=["CRITIQUE", "WARNING"]
)
kpi_filter = st.sidebar.multiselect(
    "📊 KPI",
    alertes["kpi"].unique().tolist() if not alertes.empty else [],
    default=alertes["kpi"].unique().tolist() if not alertes.empty else []
)

# ── Filtres ───────────────────────────────────────────────────────────────────
alert_f = alertes.copy()
if station != "Toutes":
    alert_f = alert_f[alert_f["station"] == station]
if severite:
    alert_f = alert_f[alert_f["severite"].isin(severite)]
if kpi_filter:
    alert_f = alert_f[alert_f["kpi"].isin(kpi_filter)]

# ── Header ────────────────────────────────────────────────────────────────────
st.title("🔔 Alertes — Surveillance KPI")
st.caption(f"Station : **{station}** | Sévérités : **{', '.join(severite)}**")
st.divider()

# ── Métriques ────────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)
n_crit  = len(alert_f[alert_f["severite"] == "CRITIQUE"])
n_warn  = len(alert_f[alert_f["severite"] == "WARNING"])
n_total = len(alert_f)
kpis_touches = alert_f["kpi"].nunique() if not alert_f.empty else 0

with col1:
    st.metric("🔴 Critiques", n_crit,
              delta="⚠️ Urgent" if n_crit > 0 else "✅ OK",
              delta_color="inverse" if n_crit > 0 else "off")
with col2:
    st.metric("🟠 Warnings", n_warn)
with col3:
    st.metric("📊 Total alertes", n_total)
with col4:
    st.metric("📈 KPIs touchés", kpis_touches)

st.divider()

# ── Alertes critiques ─────────────────────────────────────────────────────────
critiques = alert_f[alert_f["severite"] == "CRITIQUE"].head(5)
if not critiques.empty:
    st.subheader("🔴 Alertes critiques — Action requise")
    for _, row in critiques.iterrows():
        with st.container():
            st.error(
                f"🔴 **{row['station']}** | "
                f"KPI : `{row['kpi']}` | "
                f"Valeur prévue : **{row.get('valeur_predite', 0):.0f}** | "
                f"Seuil : **{row.get('seuil', 0):.0f}** | "
                f"Écart : **{row.get('ecart_pct', 0):+.1f}%** | "
                f"Statut : **{row.get('statut', 'OUVERTE')}**"
            )

# ── Warnings ──────────────────────────────────────────────────────────────────
warnings = alert_f[alert_f["severite"] == "WARNING"].head(5)
if not warnings.empty:
    st.subheader("🟠 Warnings — Surveillance renforcée")
    for _, row in warnings.iterrows():
        st.warning(
            f"🟠 **{row['station']}** | "
            f"KPI : `{row['kpi']}` | "
            f"Valeur prévue : **{row.get('valeur_predite', 0):.0f}** | "
            f"Seuil : **{row.get('seuil', 0):.0f}** | "
            f"Écart : **{row.get('ecart_pct', 0):+.1f}%**"
        )

st.divider()

# ── Graphiques ────────────────────────────────────────────────────────────────
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("📊 Alertes par station")
    if not alert_f.empty:
        count = alert_f.groupby(["station", "severite"]).size().reset_index(name="count")
        fig = px.bar(
            count, x="count", y="station",
            color="severite",
            color_discrete_map={"CRITIQUE": "#FF4D6D", "WARNING": "#FFB020"},
            template="plotly_dark", height=320,
            orientation="h", barmode="group",
            labels={"count": "Nombre", "station": "Station", "severite": "Sévérité"}
        )
        fig.update_layout(margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, use_container_width=True)

with col_right:
    st.subheader("📊 Alertes par KPI")
    if not alert_f.empty:
        count_kpi = alert_f.groupby(["kpi", "severite"]).size().reset_index(name="count")
        fig2 = px.bar(
            count_kpi, x="count", y="kpi",
            color="severite",
            color_discrete_map={"CRITIQUE": "#FF4D6D", "WARNING": "#FFB020"},
            template="plotly_dark", height=320,
            orientation="h", barmode="group",
            labels={"count": "Nombre", "kpi": "KPI", "severite": "Sévérité"}
        )
        fig2.update_layout(margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig2, use_container_width=True)

st.divider()

# ── Table complète ────────────────────────────────────────────────────────────
st.subheader("📋 Toutes les alertes")
if not alert_f.empty:
    cols_affich = ["date", "station", "kpi", "valeur_predite",
                   "seuil", "ecart_pct", "severite", "statut"]
    cols_dispo = [c for c in cols_affich if c in alert_f.columns]

    st.dataframe(
        alert_f[cols_dispo].sort_values("severite"),
        use_container_width=True,
        hide_index=True,
        column_config={
            "date":            st.column_config.DateColumn("Date"),
            "valeur_predite":  st.column_config.NumberColumn("Valeur prévue", format="%.0f"),
            "seuil":           st.column_config.NumberColumn("Seuil", format="%.0f"),
            "ecart_pct":       st.column_config.NumberColumn("Écart %", format="%.1f%%"),
            "severite":        st.column_config.TextColumn("Sévérité"),
            "statut":          st.column_config.TextColumn("Statut"),
        }
    )
else:
    st.success("✅ Aucune alerte avec les filtres sélectionnés")
