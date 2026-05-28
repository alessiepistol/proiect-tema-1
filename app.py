import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime

# --- 1. CONFIGURARE BAZĂ DE DATE ---
conn = sqlite3.connect('civic_reports.db', check_same_thread=False)
cursor = conn.cursor()

def init_db():
    """Inițializează tabelele în baza de date SQLite."""
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_name TEXT,
            category TEXT,
            description TEXT,
            status TEXT,
            date_reported TEXT,
            lat REAL,
            lon REAL
        )
    ''')
    conn.commit()

init_db()

# --- 2. DEFINIRE CLASE (OOP) ---
class Category:
    CATEGORIES = ["Groapă", "Iluminat defect", "Gunoi abandonat", "Mobilier deteriorat", "Altele"]

class User:
    def __init__(self, name):
        self.name = name

class Report:
    def __init__(self, user: User, category: str, description: str, lat: float, lon: float):
        self.user_name = user.name
        self.category = category
        self.description = description
        self.status = "Înregistrat"
        self.date_reported = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.lat = lat
        self.lon = lon

    def save_to_db(self):
        """Salvează sesizarea curentă în baza de date SQLite."""
        cursor.execute('''
            INSERT INTO reports (user_name, category, description, status, date_reported, lat, lon)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (self.user_name, self.category, self.description, self.status, self.date_reported, self.lat, self.lon))
        conn.commit()

class ReportManager:
    @staticmethod
    def get_all_reports() -> pd.DataFrame:
        """Returnează toate sesizările sub formă de DataFrame Pandas."""
        return pd.read_sql("SELECT * FROM reports", conn)

    @staticmethod
    def update_status(report_id, new_status):
        """Actualizează statusul unei sesizări."""
        cursor.execute("UPDATE reports SET status = ? WHERE id = ?", (new_status, report_id))
        conn.commit()
# --- 3. INTERFAȚA WEB (STREAMLIT) ---
st.set_page_config(page_title="CityFix - Raportare Probleme", page_icon="🏙️", layout="wide")

st.title("🏙️ Sistem de Raportare a Problemelor din Cartier")
st.markdown("Aplicație pentru implicare civică: raportează gropi, gunoi abandonat sau iluminat defect.")

# Meniu lateral pentru navigare
menu = st.sidebar.selectbox("Meniu", ["Adaugă Sesizare", "Lista Sesizări & Căutare", "Statistici & Hartă"])

if menu == "Adaugă Sesizare":
    st.header("📝 Raportează o problemă nouă")
    
    with st.form("add_report_form"):
        nume_utilizator = st.text_input("Numele tău (sau Anonim)")
        categorie = st.selectbox("Categoria", Category.CATEGORIES)
        descriere = st.text_area("Descrie problema")
        
        st.markdown("📍 **Locația problemei (Coordonate)**")
        st.caption("Implicit sunt setate coordonatele pentru Timișoara, dar le poți modifica.")
        col1, col2 = st.columns(2)
        with col1:
            lat = st.number_input("Latitudine", value=45.7489, format="%.4f")
        with col2:
            lon = st.number_input("Longitudine", value=21.2087, format="%.4f")
            
        submit = st.form_submit_button("Trimite Sesizarea")
        
        if submit:
            if descriere.strip() == "":
                st.error("Te rugăm să adaugi o descriere a problemei!")
            else:
                utilizator = User(nume_utilizator if nume_utilizator else "Anonim")
                raport = Report(utilizator, categorie, descriere, lat, lon)
                raport.save_to_db()
                st.success(f"✅ Sesizarea a fost înregistrată cu succes în categoria '{categorie}'!")

elif menu == "Lista Sesizări & Căutare":
    st.header("📋 Sesizări Înregistrate")
    
    df = ReportManager.get_all_reports()
    
    if df.empty:
        st.info("Nu există nicio sesizare înregistrată momentan.")
    else:
        st.subheader("Filtrare și Sortare")
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            filtru_cat = st.selectbox("Filtrează după categorie", ["Toate"] + Category.CATEGORIES)
        with col_f2:
            sortare = st.radio("Sortează după data raportării", ["Cele mai noi", "Cele mai vechi"])
        
        cautare = st.text_input("🔍 Caută în descriere...")

        if filtru_cat != "Toate":
            df = df[df['category'] == filtru_cat]
        
        if cautare:
            df = df[df['description'].str.contains(cautare, case=False, na=False)]
            
        if sortare == "Cele mai noi":
            df = df.sort_values(by='date_reported', ascending=False)
        else:
            df = df.sort_values(by='date_reported', ascending=True)

        st.dataframe(df, use_container_width=True)

elif menu == "Statistici & Hartă":
    st.header("📊 Statistici și Hartă interactivă")
    
    df = ReportManager.get_all_reports()
    
    if df.empty:
        st.info("Nu există date suficiente pentru statistici și hartă.")
    else:
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Distribuție pe Categorii")
            stats = df['category'].value_counts()
            st.bar_chart(stats)
            
        with col2:
            st.subheader("Status Sesizări")
            status_stats = df['status'].value_counts()
            st.bar_chart(status_stats, color="#ffaa00")

        st.divider()
        st.subheader("🗺️ Harta Sesizărilor")
        map_data = df[['lat', 'lon']].dropna()
        if not map_data.empty:
            st.map(map_data)
        else:
            st.warning("Sesizările nu au coordonate valide pentru a fi afișate pe hartă.")        