"""
app/pages/1_KPI_Actuels.py
Page KPI Actuels — Historique et comparatif
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from database import load_all

st.set_page_config(page_title="KPI Actuels", page_icon="📈", layout="wide")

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
st.sidebar.title("📈 KPI Actuels")
station = st.sidebar.selectbox(
    "📍 Station",
    ["Toutes"] + sorted(historique["station"].unique().tolist())
)
kpi = st.sidebar.selectbox(
    "📊 KPI à afficher",
    ["ca_journalier", "volume_litres", "frequentation", "score_performance"]
)
periode = st.sidebar.slider("📅 Jours d'historique", 30, 365, 90)

kpi_labels = {
    "ca_journalier":     "CA Journalier (€)",
    "volume_litres":     "Volume (L)",
    "frequentation":     "Fréquentation",
    "score_performance": "Score Performance /100"
}
kpi_colors = {
    "ca_journalier":     "#00B4D8",
    "volume_litres":     "#1FD98C",
    "frequentation":     "#F5A623",
    "score_performance": "#A78BFA"
}

# ── Filtres ───────────────────────────────────────────────────────────────────
hist_f = historique.copy()
if station != "Toutes":
    hist_f = hist_f[hist_f["station"] == station]
hist_f = hist_f[hist_f["date"] >= hist_f["date"].max() - \
                __import__("pandas").Timedelta(days=periode)]

# ── Header ────────────────────────────────────────────────────────────────────
st.title("📈 KPI Actuels — Historique")
st.caption(f"Station : **{station}** | KPI : **{kpi_labels[kpi]}** | Période : **{periode} jours**")
st.divider()

# ── Métriques ────────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)
derniere = historique.groupby("station").last().reset_index()

with col1:
    val = derniere["ca_journalier"].mean()
    st.metric("💰 CA Moyen", f"{val:,.0f} €")
with col2:
    val = derniere["volume_litres"].mean()
    st.metric("⛽ Volume Moyen", f"{val:,.0f} L")
with col3:
    val = derniere["frequentation"].mean()
    st.metric("🚗 Fréquentation", f"{val:,.0f}")
with col4:
    val = derniere["score_performance"].mean()
    st.metric("🏆 Score Moyen", f"{val:.1f}/100")

st.divider()

# ── Graphique principal ───────────────────────────────────────────────────────
st.subheader(f"📊 Évolution — {kpi_labels[kpi]}")

if station == "Toutes":
    fig = px.line(
        hist_f, x="date", y=kpi, color="station",
        template="plotly_dark", height=420,
        labels={"date": "Date", kpi: kpi_labels[kpi], "station": "Station"}
    )
else:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=hist_f["date"], y=hist_f[kpi],
        fill="tozeroy",
        fillcolor=kpi_colors[kpi] + "18",
        line=dict(color=kpi_colors[kpi], width=2),
        name=kpi_labels[kpi]
    ))
    fig.update_layout(template="plotly_dark", height=420)

fig.update_layout(
    margin=dict(l=0, r=0, t=20, b=0),
    xaxis_title="Date",
    yaxis_title=kpi_labels[kpi],
    legend=dict(orientation="h", yanchor="bottom", y=1.02)
)
st.plotly_chart(fig, use_container_width=True)

st.divider()

# ── Comparatif stations ───────────────────────────────────────────────────────
col_left, col_right = st.columns([2, 1])

with col_left:
    st.subheader("📋 Comparatif par station")
    comp = historique.groupby("station").last()[
        ["ca_journalier", "volume_litres", "frequentation", "score_performance"]
    ].reset_index()
    comp.columns = ["Station", "CA (€)", "Volume (L)", "Fréquentation", "Score /100"]

    st.dataframe(
        comp,
        use_container_width=True,
        hide_index=True,
        column_config={
            "CA (€)":      st.column_config.NumberColumn(format="%.0f €"),
            "Volume (L)":  st.column_config.NumberColumn(format="%.0f L"),
            "Score /100":  st.column_config.ProgressColumn(
                min_value=0, max_value=100, format="%.1f"
            ),
        }
    )

with col_right:
    st.subheader(f"🥇 Top stations — {kpi_labels[kpi]}")
    top = derniere.sort_values(kpi, ascending=False)[["station", kpi]].head(5)
    top.columns = ["Station", kpi_labels[kpi]]
    fig3 = px.bar(
        top, x=kpi_labels[kpi], y="Station",
        orientation="h",
        color=kpi_labels[kpi],
        color_continuous_scale=["#1FD98C", "#00B4D8"],
        template="plotly_dark", height=300
    )
    fig3.update_layout(
        margin=dict(l=0, r=0, t=10, b=0),
        showlegend=False,
        coloraxis_showscale=False
    )
    st.plotly_chart(fig3, use_container_width=True)
