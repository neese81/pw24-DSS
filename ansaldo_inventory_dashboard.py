import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from scipy.stats import norm

st.set_page_config(page_title="Ansaldo Energia - Inventory & Demand DSS", layout="wide")

st.title("Ansaldo Energia S.p.A. - Previsione della Domanda e Pianificazione Scorte")
st.markdown(
    "Mini-dashboard di supporto alle decisioni (DSS) per la gestione della ricambistica "
    "*Service* e dei componenti *Hot Gas Path* (base storica 2024-2026, orizzonte previsionale 2027)."
)


@st.cache_data
def carica_dati():
    try:
        return pd.read_csv("ansaldo_energia_domanda_storica.csv")
    except FileNotFoundError:
        # Fallback se manca il CSV locale
        np.random.seed(42)
        n_mesi = 36
        date = pd.date_range("2024-01-01", periods=n_mesi, freq="MS")
        stag = np.array([0.6, 0.7, 1.5, 1.8, 1.1, 0.6, 0.5, 0.6, 1.4, 1.7, 1.0, 0.7] * 3)

        coat = np.random.normal(40, 18, n_mesi) + np.random.choice(
            [0, 35, 50], n_mesi, p=[0.75, 0.15, 0.10]
        )
        return pd.DataFrame({
            "Data": date.strftime("%Y-%m-%d"),
            "Periodo": np.arange(1, n_mesi + 1),
            "AEN-SEAL-943A": np.round(np.random.normal(120, 8, n_mesi)).astype(int),
            "AEN-H2-SENS36": np.round(np.linspace(30, 95, n_mesi) + np.random.normal(0, 5, n_mesi)).astype(int),
            "AEN-HGP-GT26B1": np.round(50 * stag + np.random.normal(0, 4, n_mesi)).astype(int),
            "AEN-DLN-COAT04": np.maximum(5, np.round(coat)).astype(int),
        })


dati = carica_dati()

INFO_SKU = {
    "AEN-SEAL-943A": {
        "descrizione": "Guarnizioni di tenuta AE94.3A (Domanda Stazionaria)",
        "costo": 450, "lt": 1.5, "costo_ordine": 300,
    },
    "AEN-H2-SENS36": {
        "descrizione": "Sensori combustione H2-ready GT36 (Trend Crescente)",
        "costo": 1850, "lt": 2.0, "costo_ordine": 550,
    },
    "AEN-HGP-GT26B1": {
        "descrizione": "Palette turbina 1° stadio GT26 (Stagionale Outages)",
        "costo": 14200, "lt": 4.0, "costo_ordine": 1800,
    },
    "AEN-DLN-COAT04": {
        "descrizione": "Rivestimenti TBC bruciatori DLN (Variabilità Elevata)",
        "costo": 3100, "lt": 2.5, "costo_ordine": 700,
    },
}

st.sidebar.header("Configurazione Scenario")
sku = st.sidebar.selectbox(
    "Seleziona Articolo (SKU)",
    list(INFO_SKU.keys()),
    format_func=lambda k: f"{k} - {INFO_SKU[k]['descrizione'].split('(')[0].strip()}",
)
info = INFO_SKU[sku]
st.sidebar.caption(info["descrizione"])

st.sidebar.subheader("Parametri Domanda e Approvvigionamento")
molt_var = st.sidebar.slider("Moltiplicatore Variabilità (Rumore)", 0.5, 2.5, 1.0, 0.1)
var_trend = st.sidebar.slider("Variazione Trend Mensile (%)", -2.0, 5.0, 0.0, 0.5) / 100.0
amp_stag = st.sidebar.slider("Amplificazione Stagionalità", 0.5, 2.0, 1.0, 0.1)
lt = st.sidebar.slider("Lead Time Approvvigionamento (mesi)", 0.5, 6.0, float(info["lt"]), 0.5)
sl = st.sidebar.slider("Livello di Servizio Target (%)", 85.0, 99.9, 95.0, 0.5) / 100.0
h_rate = st.sidebar.slider("Tasso Mantenimento Scorte Annuo (%)", 10.0, 35.0, 20.0, 1.0) / 100.0

# Simulazione what-if sulla serie storica
y_orig = dati[sku].values.astype(float)
y_mean = np.mean(y_orig)
t_idx = np.arange(len(y_orig))
serie = np.maximum(
    1.0,
    (y_mean + (y_orig - y_mean) * molt_var * amp_stag) * ((1 + var_trend) ** (t_idx / 12.0)),
)


def calcola_previsioni(y, h=6):
    n = len(y)
    s = pd.Series(y)

    sma_fit = s.rolling(4).mean().shift(1).bfill().values
    sma_fut = np.repeat(np.mean(y[-4:]), h)

    w = np.array([0.1, 0.2, 0.3, 0.4])
    wma_fit = s.rolling(4).apply(lambda x: np.dot(x, w), raw=True).shift(1).bfill().values
    wma_fut = np.repeat(np.dot(y[-4:], w), h)

    alfa = 0.35
    ses_fit = np.zeros(n)
    ses_fit[0] = y[0]
    for i in range(1, n):
        ses_fit[i] = alfa * y[i - 1] + (1 - alfa) * ses_fit[i - 1]
    ses_fut = np.repeat(alfa * y[-1] + (1 - alfa) * ses_fit[-1], h)

    t = np.arange(n)
    t_fut = np.arange(n, n + h)

    c_lin = np.polyfit(t, y, 1)
    lin_fit = np.polyval(c_lin, t)
    lin_fut = np.polyval(c_lin, t_fut)

    # Indici stagionali sul ciclo 12 mesi (tarato sui 3 anni storici)
    idx_m = np.array([np.mean(y[m::12]) / np.mean(y) for m in range(12)])
    idx_rep = np.tile(idx_m, 3)[:n]
    y_des = y / idx_rep
    c_des = np.polyfit(t, y_des, 1)
    mult_fit = np.polyval(c_des, t) * idx_rep
    idx_fut = np.array([idx_m[(n + i) % 12] for i in range(h)])
    mult_fut = np.polyval(c_des, t_fut) * idx_fut

    return {
        "Media Mobile Semplice (k=4)": (sma_fit, sma_fut),
        "Media Mobile Ponderata": (wma_fit, wma_fut),
        "Attenuazione Esponenziale": (ses_fit, ses_fut),
        "Regressione Lineare": (lin_fit, lin_fut),
        "Moltiplicativo Stagionale": (mult_fit, mult_fut),
    }


risultati = calcola_previsioni(serie)

# Parto da t=4 così tutti i modelli sono confrontati sulla stessa finestra
righe_metriche = []
for nome, (fit, fut) in risultati.items():
    err = serie[4:] - fit[4:]
    righe_metriche.append({
        "Metodo": nome,
        "MAD": round(np.mean(np.abs(err)), 2),
        "RMSE": round(np.sqrt(np.mean(err ** 2)), 2),
        "MAPE (%)": round(np.mean(np.abs(err / serie[4:])) * 100, 2),
        "Previsione Media 2027 (6m)": round(np.mean(fut), 1),
    })

df_metriche = pd.DataFrame(righe_metriche).sort_values("RMSE")
best_nome = df_metriche.iloc[0]["Metodo"]
best_rmse = df_metriche.iloc[0]["RMSE"]
_, best_fut = risultati[best_nome]

# Dimensionamento scorte
d_media = np.mean(best_fut)
z = norm.ppf(sl)
d_annua = d_media * 12

eoq = np.sqrt((2 * d_annua * info["costo_ordine"]) / (info["costo"] * h_rate))
sc_ciclica = eoq / 2.0
sc_sicurezza = z * best_rmse * np.sqrt(lt)
sc_pipeline = d_media * lt
sc_anticipata = max(0.0, (np.max(best_fut) - d_media) * 1.5)
sc_tot = sc_ciclica + sc_sicurezza + sc_pipeline + sc_anticipata

c1, c2, c3, c4 = st.columns(4)
c1.metric("Metodo Ottimale", best_nome)
c2.metric("RMSE Modello Ottimale", f"{best_rmse:.2f} pz")
c3.metric("Lotto Economico (EOQ)", f"{eoq:.0f} pz")
c4.metric("Valore Capitale Immobilizzato", f"€ {sc_tot * info['costo']:,.0f}")

tab1, tab2, tab3 = st.tabs([
    "Andamento Domanda (2024-2026) e Previsioni 2027",
    "Confronto Accuratezza Metodi",
    "Composizione delle Scorte",
])

with tab1:
    fig = go.Figure()
    date_fut = pd.date_range("2027-01-01", periods=6, freq="MS").strftime("%Y-%m-%d")

    fig.add_trace(go.Scatter(
        x=dati["Data"], y=serie, mode="lines+markers",
        name="Domanda Storica 2024-2026",
        line=dict(color="#0F2C59", width=2.5),
    ))
    for nome, (_, fut) in risultati.items():
        is_best = nome == best_nome
        fig.add_trace(go.Scatter(
            x=date_fut, y=fut, mode="lines+markers",
            name=f"Forecast 2027: {nome}",
            line=dict(dash="solid" if is_best else "dash", width=3 if is_best else 1.5),
        ))

    fig.update_layout(
        title=f"Serie Storica (2024-2026) e Orizzonte Previsionale (1° Semestre 2027) - {sku}",
        xaxis_title="Periodo", yaxis_title="Unità (pz)", height=450,
    )
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.subheader("Indicatori di Errore sui Dati Storici (2024-2026)")
    st.dataframe(df_metriche, use_container_width=True, hide_index=True)

with tab3:
    df_scorte = pd.DataFrame({
        "Tipologia Scorta": [
            "Scorta Ciclica (EOQ/2)",
            "Scorta di Sicurezza (SS)",
            "Scorta Pipeline (In Transito)",
            "Scorta Anticipata (Stagionale)",
        ],
        "Quantità (pz)": [
            round(sc_ciclica, 1),
            round(sc_sicurezza, 1),
            round(sc_pipeline, 1),
            round(sc_anticipata, 1),
        ],
        "Valore (€)": [
            round(sc_ciclica * info["costo"], 2),
            round(sc_sicurezza * info["costo"], 2),
            round(sc_pipeline * info["costo"], 2),
            round(sc_anticipata * info["costo"], 2),
        ],
    })

    sx, dx = st.columns([1.2, 1])
    with sx:
        fig_bar = go.Figure(data=[go.Bar(
            x=df_scorte["Tipologia Scorta"],
            y=df_scorte["Quantità (pz)"],
            marker_color=["#1D5B79", "#468B97", "#EF6262", "#F3AA60"],
        )])
        fig_bar.update_layout(
            title="Ripartizione Fisica delle Scorte (Unità)",
            yaxis_title="Unità (pz)", height=400,
        )
        st.plotly_chart(fig_bar, use_container_width=True)
    with dx:
        st.subheader("Dettaglio Dimensionamento 2027")
        st.dataframe(df_scorte, use_container_width=True, hide_index=True)