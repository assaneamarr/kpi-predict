"""
app/pages/4_Anomalies.py
Page Anomalies — Isolation Forest
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from database import load_all

st.set_page_config(page_title="Anomalies", page_icon="🧠", layout="wide")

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
st.sidebar.title("🧠 Anomalies IA")
station = st.sidebar.selectbox(
    "📍 Station",
    ["Toutes"] + sorted(historique["station"].unique().tolist())
)
kpi = st.sidebar.selectbox(
    "📊 KPI",
    ["ca_journalier", "volume_litres", "frequentation", "score_performance"]
)
seuil_affich = st.sidebar.slider(
    "🎯 Seuil d'anomalie affiché", 0.0, 1.0, 0.5, 0.05
)

kpi_labels = {
    "ca_journalier":     "CA Journalier",
    "volume_litres":     "Volume",
    "frequentation":     "Fréquentation",
    "score_performance": "Score Performance"
}

# ── Filtres ───────────────────────────────────────────────────────────────────
anom_f = anomalies.copy()
if station != "Toutes":
    anom_f = anom_f[anom_f["station"] == station]

anom_k = anom_f.copy()
if "kpi" in anom_k.columns:
    anom_k = anom_k[anom_k["kpi"] == kpi]

# ── Header ────────────────────────────────────────────────────────────────────
st.title("🧠 Anomalies — Détection par Isolation Forest")
st.caption(f"Station : **{station}** | KPI : **{kpi_labels[kpi]}** | Seuil affiché : **{seuil_affich}**")
st.divider()

# ── Métriques ────────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)

score_moy  = anom_f["score_anomalie"].mean()  if not anom_f.empty else 0
score_max  = anom_f["score_anomalie"].max()   if not anom_f.empty else 0
n_critique = len(anom_f[anom_f["score_anomalie"] >= 0.70]) if not anom_f.empty else 0
n_warning  = len(anom_f[(anom_f["score_anomalie"] >= 0.50) &
                         (anom_f["score_anomalie"] < 0.70)]) if not anom_f.empty else 0

with col1:
    st.metric("🎯 Score Moyen", f"{score_moy:.3f}")
with col2:
    st.metric("⚠️ Score Max", f"{score_max:.3f}",
              delta="🔴 Critique" if score_max >= 0.70 else "🟠 Warning" if score_max >= 0.50 else "✅ OK",
              delta_color="inverse" if score_max >= 0.50 else "off")
with col3:
    st.metric("🔴 Anomalies critiques (≥0.70)", n_critique)
with col4:
    st.metric("🟠 Anomalies warnings (≥0.50)", n_warning)

st.divider()

# ── Graphique score par date ──────────────────────────────────────────────────
st.subheader(f"📈 Évolution score anomalie — {kpi_labels[kpi]}")

if not anom_k.empty:
    score_date = anom_k.groupby("date")["score_anomalie"].mean().reset_index()
    colors = score_date["score_anomalie"].apply(
        lambda v: "#FF4D6D" if v >= 0.70 else "#FFB020" if v >= 0.50 else "#00C8E0"
    )

    fig = go.Figure()

    # Zones de fond
    fig.add_hrect(y0=0.70, y1=1.0, fillcolor="rgba(255,77,109,0.06)",
                  line_width=0, annotation_text="Zone critique", annotation_position="right")
    fig.add_hrect(y0=0.50, y1=0.70, fillcolor="rgba(255,176,32,0.06)",
                  line_width=0, annotation_text="Zone warning", annotation_position="right")

    # Courbe score
    fig.add_trace(go.Scatter(
        x=score_date["date"],
        y=score_date["score_anomalie"],
        fill="tozeroy",
        fillcolor="rgba(0,200,224,0.06)",
        line=dict(color="#00C8E0", width=2),
        name="Score anomalie",
        mode="lines+markers",
        marker=dict(color=list(colors), size=5)
    ))

    # Seuils
    fig.add_hline(y=0.70, line_dash="dash", line_color="#FF4D6D",
                  annotation_text="Seuil critique 0.70", annotation_position="top left")
    fig.add_hline(y=0.50, line_dash="dash", line_color="#FFB020",
                  annotation_text="Seuil warning 0.50", annotation_position="top left")

    fig.update_layout(
        template="plotly_dark",
        height=400,
        margin=dict(l=0, r=0, t=20, b=0),
        yaxis=dict(range=[0, 1], title="Score anomalie"),
        xaxis_title="Date"
    )
    st.plotly_chart(fig, use_container_width=True)

st.divider()

# ── Score par KPI + Top anomalies ─────────────────────────────────────────────
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("📊 Score moyen par KPI")
    if not anom_f.empty and "kpi" in anom_f.columns:
        score_kpi = anom_f.groupby("kpi")["score_anomalie"].mean().reset_index()
        score_kpi = score_kpi.sort_values("score_anomalie", ascending=True)

        fig2 = px.bar(
            score_kpi, x="score_anomalie", y="kpi",
            orientation="h",
            color="score_anomalie",
            color_continuous_scale=["#1FD98C", "#FFB020", "#FF4D6D"],
            range_color=[0, 1],
            template="plotly_dark", height=320,
            labels={"score_anomalie": "Score", "kpi": "KPI"}
        )
        fig2.add_vline(x=0.70, line_dash="dash", line_color="#FF4D6D",
                       annotation_text="Seuil critique")
        fig2.add_vline(x=0.50, line_dash="dash", line_color="#FFB020",
                       annotation_text="Seuil warning")
        fig2.update_layout(
            margin=dict(l=0, r=0, t=10, b=0),
            coloraxis_showscale=False
        )
        st.plotly_chart(fig2, use_container_width=True)

with col_right:
    st.subheader("📋 Top anomalies détectées")
    if not anom_f.empty:
        cols = ["date", "station", "kpi", "score_anomalie", "severite"]
        cols_dispo = [c for c in cols if c in anom_f.columns]

        top = anom_f[anom_f["score_anomalie"] >= seuil_affich]\
            .sort_values("score_anomalie", ascending=False).head(15)

        if top.empty:
            st.info(f"Aucune anomalie avec score ≥ {seuil_affich}")
        else:
            st.dataframe(
                top[cols_dispo],
                use_container_width=True,
                hide_index=True,
                column_config={
                    "date":            st.column_config.DateColumn("Date"),
                    "score_anomalie":  st.column_config.ProgressColumn(
                        "Score", min_value=0, max_value=1, format="%.3f"
                    ),
                    "severite":        st.column_config.TextColumn("Sévérité"),
                }
            )

st.divider()

# ── Distribution des scores ───────────────────────────────────────────────────
st.subheader("📊 Distribution des scores d'anomalie")
if not anom_f.empty:
    fig3 = px.histogram(
        anom_f, x="score_anomalie",
        nbins=30,
        color_discrete_sequence=["#00C8E0"],
        template="plotly_dark",
        height=280,
        labels={"score_anomalie": "Score anomalie", "count": "Nombre"}
    )
    fig3.add_vline(x=0.70, line_dash="dash", line_color="#FF4D6D",
                   annotation_text="Critique")
    fig3.add_vline(x=0.50, line_dash="dash", line_color="#FFB020",
                   annotation_text="Warning")
    fig3.update_layout(margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig3, use_container_width=True)
