"""
app/pages/2_Predictions.py
Page Prédictions — Réel vs Prévu
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from database import load_all

st.set_page_config(page_title="Prédictions", page_icon="🔮", layout="wide")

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
st.sidebar.title("🔮 Prédictions")
station = st.sidebar.selectbox(
    "📍 Station",
    ["Toutes"] + sorted(historique["station"].unique().tolist())
)
kpi = st.sidebar.selectbox(
    "📊 KPI",
    ["ca_journalier", "volume_litres", "frequentation", "score_performance"]
)
horizon = st.sidebar.radio("🔮 Horizon", [7, 30], horizontal=True)

kpi_labels = {
    "ca_journalier":     "CA Journalier (€)",
    "volume_litres":     "Volume (L)",
    "frequentation":     "Fréquentation",
    "score_performance": "Score Performance"
}

# ── Filtres ───────────────────────────────────────────────────────────────────
hist_f = historique if station == "Toutes" else historique[historique["station"] == station]
pred_f = predictions[
    (predictions["kpi"] == kpi) &
    (predictions["horizon_jours"] == horizon)
]
if station != "Toutes":
    pred_f = pred_f[pred_f["station"] == station]

# ── Header ────────────────────────────────────────────────────────────────────
st.title("🔮 Prédictions J+7 / J+30")
st.caption(f"Station : **{station}** | KPI : **{kpi_labels[kpi]}** | Horizon : **J+{horizon}**")
st.divider()

# ── Métriques ────────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)

reel  = hist_f[kpi].mean() if not hist_f.empty else 0
prevu = pred_f["valeur_predite"].mean() if not pred_f.empty else 0
ecart = ((prevu - reel) / reel * 100) if reel else 0
conf_moy = (
    (pred_f["borne_sup_90"] - pred_f["borne_inf_90"]).mean() / 2
    if not pred_f.empty else 0
)

with col1:
    st.metric("📊 Valeur Réelle (moy.)", f"{reel:,.1f}")
with col2:
    st.metric(
        f"🔮 Prévu J+{horizon} (moy.)", f"{prevu:,.1f}",
        delta=f"{ecart:+.1f}%",
        delta_color="inverse" if ecart < -5 else "normal"
    )
with col3:
    statut = "🔴 BAISSE PRÉVUE" if ecart < -5 else "🟢 STABLE" if abs(ecart) < 5 else "📈 HAUSSE"
    st.metric("🚦 Statut prévision", statut)
with col4:
    st.metric("📏 Incertitude ±", f"{conf_moy:,.1f}")

st.divider()

# ── Graphique Réel vs Prévu ───────────────────────────────────────────────────
st.subheader(f"📈 Réel vs Prévision — {kpi_labels[kpi]} (J+{horizon})")

fig = go.Figure()

# Historique réel
hist_kpi = hist_f.groupby("date")[kpi].mean().reset_index()
fig.add_trace(go.Scatter(
    x=hist_kpi["date"], y=hist_kpi[kpi],
    name="✅ Réel",
    line=dict(color="#00B4D8", width=2.5),
    mode="lines"
))

if not pred_f.empty:
    pred_g = pred_f.groupby("date").agg({
        "valeur_predite": "mean",
        "borne_inf_90":   "mean",
        "borne_sup_90":   "mean"
    }).reset_index()

    # Zone de confiance
    fig.add_trace(go.Scatter(
        x=list(pred_g["date"]) + list(pred_g["date"][::-1]),
        y=list(pred_g["borne_sup_90"]) + list(pred_g["borne_inf_90"][::-1]),
        fill="toself",
        fillcolor="rgba(167,139,250,0.12)",
        line=dict(color="rgba(0,0,0,0)"),
        name="Intervalle confiance 90%",
        showlegend=True
    ))

    # Courbe prévision
    fig.add_trace(go.Scatter(
        x=pred_g["date"], y=pred_g["valeur_predite"],
        name=f"🔮 Prévu J+{horizon}",
        line=dict(color="#A78BFA", width=2.5, dash="dash"),
        mode="lines+markers",
        marker=dict(size=5, color="#A78BFA")
    ))

    # Ligne verticale séparation
    split_date = hist_kpi["date"].max()
    fig.add_vline(
        x=split_date, line_dash="dot",
        line_color="rgba(255,255,255,0.3)",
        annotation_text="Aujourd'hui",
        annotation_position="top"
    )

fig.update_layout(
    template="plotly_dark",
    height=450,
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    margin=dict(l=0, r=0, t=30, b=0),
    xaxis_title="Date",
    yaxis_title=kpi_labels[kpi]
)
st.plotly_chart(fig, use_container_width=True)

st.divider()

# ── Comparaison par station ───────────────────────────────────────────────────
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("📊 Prévision par station")
    if not predictions.empty:
        pred_station = predictions[
            (predictions["kpi"] == kpi) &
            (predictions["horizon_jours"] == horizon)
        ].groupby("station")["valeur_predite"].mean().reset_index()
        pred_station.columns = ["Station", f"Prévu J+{horizon}"]

        fig2 = px.bar(
            pred_station,
            x=f"Prévu J+{horizon}", y="Station",
            orientation="h",
            color=f"Prévu J+{horizon}",
            color_continuous_scale=["#FF4D6D", "#FFB020", "#1FD98C"],
            template="plotly_dark", height=300
        )
        fig2.update_layout(
            margin=dict(l=0, r=0, t=10, b=0),
            coloraxis_showscale=False
        )
        st.plotly_chart(fig2, use_container_width=True)

with col_right:
    st.subheader(f"📋 Détail prédictions J+{horizon}")
    if not pred_f.empty:
        affich = pred_f[[
            "date", "station", "valeur_predite",
            "borne_inf_90", "borne_sup_90"
        ]].head(15)
        st.dataframe(
            affich,
            use_container_width=True,
            hide_index=True,
            column_config={
                "date":            st.column_config.DateColumn("Date"),
                "valeur_predite":  st.column_config.NumberColumn("Valeur prévue", format="%.1f"),
                "borne_inf_90":    st.column_config.NumberColumn("Borne inf", format="%.1f"),
                "borne_sup_90":    st.column_config.NumberColumn("Borne sup", format="%.1f"),
            }
        )
