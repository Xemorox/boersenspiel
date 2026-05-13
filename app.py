import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import json
import os
from datetime import datetime

st.set_page_config(page_title="Profi Börsenspiel", layout="wide")
SAVE_FILE = "spielstand.json"
ZINSSATZ_PA = 0.02  # 2% Zinsen pro Jahr auf Barbestand

MARKTPLATZ = {
    "US Tech & KI": {"NVDA": "Nvidia", "AAPL": "Apple", "MSFT": "Microsoft", "GOOGL": "Google", "AMZN": "Amazon", "TSLA": "Tesla", "META": "Meta (FB)", "AVGO": "Broadcom", "NFLX": "Netflix", "PLTR": "Palantir"},
    "Deutschland": {"SAP.DE": "SAP", "SIE.DE": "Siemens", "DTE.DE": "Deutsche Telekom", "AIR.DE": "Airbus", "VOW3.DE": "Volkswagen", "ALV.DE": "Allianz", "BMW.DE": "BMW", "BAS.DE": "BASF", "IFX.DE": "Infineon", "DBK.DE": "Deutsche Bank", "LHA.DE": "Lufthansa", "RWE.DE": "RWE"},
    "US Klassiker": {"KO": "Coca-Cola", "DIS": "Disney", "MCD": "McDonald's", "WMT": "Walmart", "JPM": "JP Morgan", "V": "Visa", "PG": "Procter & Gamble", "NKE": "Nike", "JNJ": "Johnson & Johnson", "GS": "Goldman Sachs"},
    "Luxus & Lifestyle": {"RACE": "Ferrari", "MC.PA": "LVMH", "RMS.PA": "Hermès", "ABNB": "Airbnb", "OR.PA": "L'Oréal", "LVMH.DE": "LVMH (Ger)", "P911.DE": "Porsche"},
    "Gaming & Entertainment": {"7974.T": "Nintendo", "SONY": "Sony", "EA": "Electronic Arts", "TTWO": "Take-Two", "UBI.PA": "Ubisoft"},
    "Krypto & Hebel": {"BTC-USD": "Bitcoin", "ETH-USD": "Ethereum", "COIN": "Coinbase", "TQQQ": "3x Hebel Nasdaq", "SOXL": "3x Hebel Chips", "BITO": "Bitcoin ETF", "MSTR": "MicroStrategy"}
}

DEUTSCHE_INFOS = {
    "NVDA": "Nvidia: Weltmarktführer für KI-Chips und Grafikkarten.",
    "AAPL": "Apple: iPhone-Hersteller und wertvollstes Lifestyle-Tech-Unternehmen.",
    "7974.T": "Nintendo: Japanischer Videospiel-Gigant (Mario, Zelda, Switch).",
    "TSLA": "Tesla: Pionier für Elektroautos und autonomes Fahren.",
    "KO": "Coca-Cola: Der weltweit größte Getränkehersteller.",
    "TQQQ": "3x Hebel Nasdaq: Gewinne und Verluste zählen dreifach!",
    "BTC-USD": "Bitcoin: Die erste und größte Kryptowährung der Welt.",
    "VOW3.DE": "Volkswagen: Einer der größten Autohersteller der Welt.",
    "SIE.DE": "Siemens: Deutscher Traditionskonzern für Industrie und Technik.",
    "RACE": "Ferrari: Luxus-Sportwagenhersteller mit extrem hohen Margen."
}

if 'cash' not in st.session_state: st.session_state.cash = 100000.0
if 'portfolio' not in st.session_state: st.session_state.portfolio = {}
if 'total_zinsen' not in st.session_state: st.session_state.total_zinsen = 0.0
if 'last_update' not in st.session_state: st.session_state.last_update = datetime.now().isoformat()

def save_game():
    data = {
        "cash": st.session_state.cash,
        "portfolio": st.session_state.portfolio,
        "total_zinsen": st.session_state.total_zinsen,
        "last_update": datetime.now().isoformat()
    }
    with open(SAVE_FILE, "w") as f:
        json.dump(data, f)

def load_game():
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r") as f:
                data = json.load(f)
                st.session_state.cash = data.get("cash", 100000.0)
                st.session_state.portfolio = data.get("portfolio", {})
                st.session_state.total_zinsen = data.get("total_zinsen", 0.0)
                
                # Zinsberechnung für die Zeit der Abwesenheit
                last_time = datetime.fromisoformat(data.get("last_update"))
                diff = datetime.now() - last_time
                jahre = diff.total_seconds() / (365 * 24 * 3600)
                zins_gewinn = st.session_state.cash * ZINSSATZ_PA * jahre
                if zins_gewinn > 0:
                    st.session_state.cash += zins_gewinn
                    st.session_state.total_zinsen += zins_gewinn
        except: pass

load_game()

st.sidebar.title("💰 Mein Konto")
st.sidebar.metric("Barbestand", f"{st.session_state.cash:,.2f} €")
st.sidebar.write(f"🏦 Zinsen erhalten: {st.session_state.total_zinsen:,.4f} €")

progress = min(st.session_state.cash / 1000000, 1.0)
st.sidebar.write("---")
st.sidebar.write(f"🎯 **Weg zur Million: {progress*100:.1f}%**")
st.sidebar.progress(progress)

if st.sidebar.button("🗑️ Spielstand löschen"):
    if os.path.exists(SAVE_FILE): os.remove(SAVE_FILE)
    for key in list(st.session_state.keys()): del st.session_state[key]
    st.rerun()

def display_portfolio(show_sell_button=False):
    valid_portfolio = {t: i for t, i in st.session_state.portfolio.items() if i.get('menge', 0) > 0}
    
    if not valid_portfolio:
        st.info("Noch keine Aktien im Depot.")
        return

    # Header für die Tabelle
    cols = st.columns([2, 1, 1, 1, 1, 1] + ([1] if show_sell_button else []))
    cols[0].write("**Name**")
    cols[1].write("**Menge**")
    cols[2].write("**Kaufkurs**")
    cols[3].write("**Aktuell**")
    cols[4].write("**GuV €**")
    cols[5].write("**GuV %**")
    if show_sell_button: cols[6].write("**Aktion**")
    st.write("---")

    for ticker, info in valid_portfolio.items():
        try:
            # Live Preis holen & Umrechnen
            aktie = yf.Ticker(ticker)
            curr_preis = aktie.fast_info['last_price']
            if ticker.endswith(".T"):
                rate = yf.Ticker("EURJPY=X").fast_info['last_price']
                curr_preis /= rate
            elif ticker.endswith("-USD") or any(x in ticker for x in ["NVDA", "AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "KO", "DIS"]):
                rate = yf.Ticker("EURUSD=X").fast_info['last_price']
                curr_preis /= rate
        except:
            curr_preis = info.get('preis', 0.0)

        menge = info.get('menge', 0)
        kauf_preis = info.get('preis', 0.0)
        guv_euro = (curr_preis - kauf_preis) * menge
        guv_prozent = ((curr_preis / kauf_preis) - 1) * 100 if kauf_preis > 0 else 0
        
        color = "green" if guv_euro >= 0 else "red"
        
        r = st.columns([2, 1, 1, 1, 1, 1] + ([1] if show_sell_button else []))
        r[0].write(f"**{info.get('name', ticker)}**")
        r[1].write(f"{menge}")
        r[2].write(f"{kauf_preis:.2f} €")
        r[3].write(f"{curr_preis:.2f} €")
        r[4].write(f":{color}[{guv_euro:+,.2f} €]")
        r[5].write(f":{color}[{guv_prozent:+.2f} %]")
        
        if show_sell_button:
            if r[6].button("Verkaufen", key=f"sell_{ticker}"):
                erlös = (menge * curr_preis) - 5.0
                st.session_state.cash += erlös
                del st.session_state.portfolio[ticker]
                save_game()
                st.success(f"{info.get('name')} verkauft!")
                st.rerun()

tab1, tab2, tab3, tab4 = st.tabs(["📈 Handelszentrum", "💼 Mein Depot", "📊 Verteilung", "🎰 Wettbüro"])

with tab1:
    col1, col2 = st.columns([2, 1])
    with col1:
        st.write("### 🛒 Aktien auswählen")
        kat = st.selectbox("Kategorie", list(MARKTPLATZ.keys()))
        ticker_map = MARKTPLATZ[kat]
        name_auswahl = st.selectbox("Aktie wählen", list(ticker_map.values()))
        ticker_sym = [k for k, v in ticker_map.items() if v == name_auswahl][0]
        
        # Echtzeit-Kurs holen
        preis = 0.0
        try:
            aktie = yf.Ticker(ticker_sym)
            preis = aktie.fast_info['last_price']
            # Währungsumrechnung
            if ticker_sym.endswith(".T"):
                rate = yf.Ticker("EURJPY=X").fast_info['last_price']
                preis /= rate
            elif ticker_sym.endswith("-USD") or any(x in ticker_sym for x in ["NVDA", "AAPL", "MSFT", "GOOGL"]):
                rate = yf.Ticker("EURUSD=X").fast_info['last_price']
                preis /= rate
        except: preis = 0.0

        if preis > 0:
            st.metric(f"Aktueller Kurs: {name_auswahl}", f"{preis:.2f} €")
            # Chart anzeigen
            hist_30d = aktie.history(period="30d")
            fig = go.Figure(data=[go.Scatter(x=hist_30d.index, y=hist_30d['Close'], line=dict(color='#00ff88', width=3))])
            fig.update_layout(template="plotly_dark", height=250, margin=dict(l=20, r=20, t=20, b=20))
            st.plotly_chart(fig, use_container_width=True)
            
            # Deutsche Info anzeigen
            if ticker_sym in DEUTSCHE_INFOS:
                st.info(DEUTSCHE_INFOS[ticker_sym])
        else:
            st.warning("Kurs aktuell nicht verfügbar.")

    with col2:
        st.write("### 🛍️ Order")
        menge = st.number_input("Stückzahl", min_value=1, value=10)
        provision = 5.0
        kosten = (menge * preis) + provision if preis > 0 else 0
        st.write(f"Gesamtkosten: **{kosten:,.2f} €**")
        st.caption("(Inkl. 5€ Gebühr)")
        
        if st.button("✅ KAUFEN", use_container_width=True):
            if preis > 0 and st.session_state.cash >= kosten:
                st.session_state.cash -= kosten
                # Portfolio aktualisieren
                old_info = st.session_state.portfolio.get(ticker_sym, {'menge': 0, 'preis': 0.0})
                new_menge = old_info['menge'] + menge
                new_preis = ((old_info['menge'] * old_info['preis']) + kosten) / new_menge
                st.session_state.portfolio[ticker_sym] = {'menge': new_menge, 'preis': new_preis, 'name': name_auswahl}
                save_game()
                st.success(f"{menge} Stück {name_auswahl} gekauft!")
                st.rerun()
            else: st.error("Nicht genug Geld!")

    st.write("---")
    st.write("### 📋 Deine aktuellen Bestände (Schnellansicht)")
    display_portfolio(show_sell_button=False)

with tab2:
    st.write("### 💼 Depot-Verwaltung")
    display_portfolio(show_sell_button=True)

with tab3:
    st.write("### 📊 Vermögensverteilung")
    # Daten für Pie-Chart sammeln
    labels = ["Bargeld"] + [i['name'] for i in st.session_state.portfolio.values() if i['menge'] > 0]
    values = [st.session_state.cash] + [i['menge'] * i['preis'] for i in st.session_state.portfolio.values() if i['menge'] > 0]
    
    if len(values) > 1:
        fig_pie = go.Figure(data=[go.Pie(labels=labels, values=values, hole=.4)])
        fig_pie.update_layout(template="plotly_dark")
        st.plotly_chart(fig_pie)
    else:
        st.info("Kauf erst ein paar Aktien, um deine Verteilung zu sehen.")

with tab4:
    st.write("### 🎰 Das Wettbüro & Hacker")
    c1, c2 = st.columns(2)
    with c1:
        st.write("#### 🎲 Glücksspiel")
        wette = st.number_input("Wetteinsatz (€)", min_value=100, value=1000)
        if st.button("🔥 Alles oder Nichts (20% Chance)"):
            import random
            if st.session_state.cash >= wette:
                if random.random() < 0.2:
                    st.session_state.cash += wette * 4
                    st.balloons()
                    st.success("JACKPOT! Du hast gewonnen.")
                else:
                    st.session_state.cash -= wette
                    st.error("Der Informant ist untergetaucht... Geld weg.")
                save_game(); st.rerun()
    with c2:
        st.write("#### 💻 Hacker bestechen")
        if not st.session_state.portfolio:
            st.warning("Du brauchst erst Aktien in deinem Depot!")
        else:
            target = st.selectbox("Ziel-Aktie", [i['name'] for i in st.session_state.portfolio.values()])
            if st.button("🚀 Hacker aktivieren (5.000 €)"):
                if st.session_state.cash >= 5000:
                    import random
                    st.session_state.cash -= 5000
                    if random.random() < 0.35:
                        for t, info in st.session_state.portfolio.items():
                            if info['name'] == target:
                                bonus = (info['menge'] * info['preis']) * 0.15
                                st.session_state.cash += bonus
                                st.balloons()
                                st.success(f"Manipulation erfolgreich! +{bonus:,.2f} € Bonus.")
                                break
                    else: st.error("Hacker wurden von der Börsenaufsicht erwischt!")
                    save_game(); st.rerun()

save_game()