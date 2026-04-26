"""
app/main_app.py
Page d'accueil — Dashboard KPI Predict
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

import streamlit as st
from database import load_all

st.set_page_config(
    page_title="KPI Predict — IA",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── CSS custom ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    [data-testid="stMetricValue"] { font-size: 2rem; font-weight: 700; }
    [data-testid="stMetricDelta"] { font-size: 0.9rem; }
    .block-container { padding-top: 2rem; }
    div[data-testid="metric-container"] {
        background: #0F1720;
        border: 1px solid rgba(0,200,224,0.15);
        border-radius: 12px;
        padding: 16px 20px;
    }
</style>
""", unsafe_allow_html=True)

# ── Data ──────────────────────────────────────────────────────────────────────
historique, predictions, anomalies, alertes = load_all()

# ── Sidebar ───────────────────────────────────────────────────────────────────
st.sidebar.title("📊 KPI Predict")
st.sidebar.caption("Pipeline IA — Stations service")
st.sidebar.divider()

station = st.sidebar.selectbox(
    "📍 Station",
    ["Toutes"] + sorted(historique["station"].unique().tolist())
)

st.sidebar.divider()
if st.sidebar.button("🔄 Rafraîchir les données"):
    st.cache_data.clear()
    st.rerun()

st.sidebar.divider()
st.sidebar.info(
    "**Modèle** : Random Forest\n\n"
    "**Anomalies** : Isolation Forest\n\n"
    "**Base** : SQLite\n\n"
    "**Horizons** : J+7 · J+30"
)

# ── Filtres ───────────────────────────────────────────────────────────────────
hist_f  = historique if station == "Toutes" else historique[historique["station"] == station]
alert_f = alertes    if station == "Toutes" else alertes[alertes["station"] == station]
anom_f  = anomalies  if station == "Toutes" else anomalies[anomalies["station"] == station]

# ── Header ────────────────────────────────────────────────────────────────────
st.title("📊 KPI Predict — Dashboard IA")
st.caption("Prédiction des KPI · Détection d'anomalies · Alertes automatiques")
st.divider()

# ── KPI Cards ────────────────────────────────────────────────────────────────
col1, col2, col3, col4, col5 = st.columns(5)

ca_reel  = hist_f["ca_journalier"].iloc[-1]  if not hist_f.empty else 0
vol_reel = hist_f["volume_litres"].iloc[-1]  if not hist_f.empty else 0
freq     = hist_f["frequentation"].iloc[-1]  if not hist_f.empty else 0
score    = hist_f["score_performance"].iloc[-1] if not hist_f.empty else 0
n_crit   = len(alert_f[alert_f["severite"] == "CRITIQUE"])
n_warn   = len(alert_f[alert_f["severite"] == "WARNING"])

with col1:
    st.metric("💰 CA Journalier", f"{ca_reel:,.0f} €")
with col2:
    st.metric("⛽ Volume", f"{vol_reel:,.0f} L")
with col3:
    st.metric("🚗 Fréquentation", f"{int(freq):,}")
with col4:
    st.metric(
        "🔴 Alertes Critiques", n_crit,
        delta="⚠️ Action requise" if n_crit > 0 else "✅ OK",
        delta_color="inverse" if n_crit > 0 else "off"
    )
with col5:
    st.metric("🟠 Warnings", n_warn)

st.divider()

# ── Résumé ────────────────────────────────────────────────────────────────────
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("🔔 Dernières alertes critiques")
    critiques = alert_f[alert_f["severite"] == "CRITIQUE"].head(5)
    if critiques.empty:
        st.success("✅ Aucune alerte critique active")
    else:
        for _, row in critiques.iterrows():
            st.error(
                f"🔴 **{row['station']}** | `{row['kpi']}` | "
                f"Prévu : **{row.get('valeur_predite', 0):.0f}** | "
                f"Seuil : **{row.get('seuil', 0):.0f}** | "
                f"Écart : **{row.get('ecart_pct', 0):+.1f}%**"
            )

with col_right:
    st.subheader("🧠 Résumé modèle IA")

    col_a, col_b = st.columns(2)
    with col_a:
        score_moy = anom_f["score_anomalie"].mean() if not anom_f.empty else 0
        st.metric("Score anomalie moyen", f"{score_moy:.3f}")
        n_anom = len(anom_f[anom_f["score_anomalie"] >= 0.70]) if not anom_f.empty else 0
        st.metric("Anomalies détectées", n_anom)

    with col_b:
        n_stations = historique["station"].nunique()
        st.metric("Stations surveillées", n_stations)
        n_pred = len(predictions)
        st.metric("Prédictions générées", n_pred)

st.divider()

# ── Tableau comparatif ────────────────────────────────────────────────────────
st.subheader("📋 Vue globale — Toutes les stations")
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
        "Score /100":  st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f"),
    }
)

st.divider()
st.caption("👈 Navigue entre les pages dans le menu à gauche")
