import unicodedata
import re
import os
import streamlit as st
import pandas as pd
import urllib.parse
from datetime import date, timedelta, datetime
from generador_pdf_viajes import generar_pdf_viajes
import gspread
from google.oauth2.service_account import Credentials

# --- CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(page_title="Cotizador Seguro de Viaje | YQ Corredores", page_icon="🛡️", layout="centered")

st.markdown("""
    <style>
        /* Ocultar cabecera, menú y marca de agua */
        header:not[data-testid="stHeader"], [data-testid="stToolbar"],
        footer, .stApp > footer, [data-testid="stBottom"], [data-testid="stBottomBar"],
        [data-testid="stViewerBadge"], [class*="embeddedAppMetaInfoBar"], [class*="viewerBadge"] {
            display: none !important;
            visibility: hidden !important;
        }
        a[href*="streamlit"] {display: none !important; pointer-events: none !important;}
        .block-container {padding-top: 1.5rem; padding-bottom: 2rem;}

        /* Botón principal (Generar Propuesta) */
        div.stButton > button[kind="primary"] {
            background-color: #03318e !important;
            color: white !important;
            border: 2px solid #03318e !important;
            border-radius: 8px !important;
            height: 48px !important;
        }
        div.stButton > button[kind="primary"]:hover {
            background-color: #022266 !important;
            border-color: #022266 !important;
        }
        div.stButton > button[kind="primary"] * {
            font-size: 16px !important;
            font-weight: 700 !important;
            color: white !important;
        }

        /* Botón Descargar PDF */
        div[data-testid="stDownloadButton"] button {
            background-color: #03318e !important;
            color: white !important;
            border: 2px solid #03318e !important;
            border-radius: 8px !important;
            height: 48px !important;
            width: 100% !important;
        }
        div[data-testid="stDownloadButton"] button:hover {
            background-color: #022266 !important;
        }
        div[data-testid="stDownloadButton"] button * {
            font-size: 16px !important;
            font-weight: 700 !important;
            color: white !important;
        }

        /* Tarjetas corporativas */
        .yq-card {
            background-color: #F8F9FA;
            border-left: 4px solid #089685;
            border-radius: 8px;
            padding: 16px 12px;
            text-align: center;
            min-height: 115px;
            box-shadow: 0 2px 6px rgba(0,0,0,0.04);
        }
        .yq-card-title {
            color: #03318e;
            font-weight: 700;
            font-size: 15px;
            margin-bottom: 6px;
        }
        .yq-card-text {
            color: #555555;
            font-size: 13px;
            line-height: 1.35;
        }
       /* Mostrar cabecera del calendario (Mes, Año y flechas) */
        header:not([data-testid="stHeader"]) {
            display: flex !important;
            visibility: visible !important;
            opacity: 1 !important;
            background-color: #03318e !important;
            border-radius: 8px 8px 0 0 !important;
            padding: 6px 8px !important;
        }
        header:not([data-testid="stHeader"]) button,
        header:not([data-testid="stHeader"]) span,
        header:not([data-testid="stHeader"]) div {
            color: #FFFFFF !important;
            background-color: transparent !important;
            font-weight: 700 !important;
            visibility: visible !important;
            opacity: 1 !important;
        }
       header:not([data-testid="stHeader"]) svg {
            color: #FFFFFF !important;
            fill: #FFFFFF !important;
        }
        header:not([data-testid="stHeader"]) svg path:not([fill="none"]) {
            fill: #FFFFFF !important;
        }
    </style>
""", unsafe_allow_html=True)

def obtener_hora_peru():
    return datetime.utcnow() - timedelta(hours=5)

def get_gspread_client():
    try:
        if "gcp_service_account" not in st.secrets:
            return None
        scopes = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
        creds_dict = dict(st.secrets["gcp_service_account"])
        credentials = Credentials.from_service_account_info(creds_dict, scopes=scopes)
        return gspread.authorize(credentials)
    except Exception as e:
        print(f"Error conexión Google Sheets: {e}")
        return None

def guardar_en_sheets(datos_fila):
    try:
        client = get_gspread_client()
        if not client:
            return
        sheet = client.open("Cotizaciones_Viaje").sheet1
        sheet.append_row(datos_fila)
    except Exception as e:
        print(f"Error al guardar en Cotizaciones_Viaje: {e}")

def descargar_historial_sheets():
    try:
        client = get_gspread_client()
        if not client:
            return pd.DataFrame()
        sheet = client.open("Cotizaciones_Viaje").sheet1
        return pd.DataFrame(sheet.get_all_records())
    except Exception as e:
        st.error(f"Error descargando historial: {e}")
        return pd.DataFrame()
# --- ESTILOS CSS (MODO CAMALEÓN PARA IFRAME) ---
st.markdown("""
    <style>
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        header {visibility: hidden;}
        .block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
    </style>
""", unsafe_allow_html=True)

# --- ESTADO DE SESIÓN ---
if "clave_admin" not in st.session_state:
    st.session_state["clave_admin"] = ""
if "edades_viajeros" not in st.session_state:
    st.session_state["edades_viajeros"] = [30]
if "resultados_viaje" not in st.session_state:
    st.session_state["resultados_viaje"] = None
if "folio_viaje" not in st.session_state:
    st.session_state["folio_viaje"] = 100

es_admin = (st.session_state.get("clave_admin", "") == "ADMIN2026")
es_cliente = not es_admin

# --- BASE DE DATOS: PAÍSES Y ZONAS ---
PAISES_SCHENGEN = [
    "Alemania", "Austria", "Bélgica", "Dinamarca", "Eslovaquia", "Eslovenia",
    "España", "Estonia", "Finlandia", "Francia", "Grecia", "Hungría", "Islandia",
    "Italia", "Letonia", "Liechtenstein", "Lituania", "Luxemburgo", "Malta",
    "Noruega", "Países Bajos (Holanda)", "Polonia", "Portugal", "República Checa",
    "Suecia", "Suiza"
]

PAISES_DESTINO = {
    # USA & Canadá
    "Estados Unidos": "USA & CANADÁ", "Canadá": "USA & CANADÁ",
    # América Latina y Caribe
    "Argentina": "AMÉRICA LATINA", "Bolivia": "AMÉRICA LATINA", "Brasil": "AMÉRICA LATINA",
    "Chile": "AMÉRICA LATINA", "Colombia": "AMÉRICA LATINA", "Costa Rica": "AMÉRICA LATINA",
    "Cuba": "AMÉRICA LATINA", "Ecuador": "AMÉRICA LATINA", "El Salvador": "AMÉRICA LATINA",
    "Guatemala": "AMÉRICA LATINA", "México": "AMÉRICA LATINA", "Panamá": "AMÉRICA LATINA",
    "Paraguay": "AMÉRICA LATINA", "República Dominicana": "AMÉRICA LATINA",
    "Uruguay": "AMÉRICA LATINA", "Venezuela": "AMÉRICA LATINA", "Caribe / Otros Latam": "AMÉRICA LATINA",
    # Europa (Schengen + Resto)
    **{p: "EUROPA" for p in PAISES_SCHENGEN},
    "Reino Unido": "EUROPA", "Irlanda": "EUROPA", "Turquía": "EUROPA", "Resto de Europa": "EUROPA",
    # Resto del Mundo
    "Australia": "RESTO DEL MUNDO", "China": "RESTO DEL MUNDO", "Corea del Sur": "RESTO DEL MUNDO",
    "Egipto": "RESTO DEL MUNDO", "Emiratos Árabes Unidos": "RESTO DEL MUNDO", "India": "RESTO DEL MUNDO",
    "Japón": "RESTO DEL MUNDO", "Nueva Zelanda": "RESTO DEL MUNDO", "Sudáfrica": "RESTO DEL MUNDO",
    "Tailandia": "RESTO DEL MUNDO", "Múltiples Destinos / Resto del Mundo": "RESTO DEL MUNDO"
}

# --- TARIFARIO LA POSITIVA (PRIMA COMERCIAL + IGV EN US$) ---
TARIFAS_LP = [
    (5,   {"Clásico": 27,  "Continental VIP": 37,  "Europa": 37}),
    (10,  {"Clásico": 31,  "Continental VIP": 55,  "Europa": 55}),
    (15,  {"Clásico": 36,  "Continental VIP": 74,  "Europa": 74}),
    (20,  {"Clásico": 45,  "Continental VIP": 86,  "Europa": 86}),
    (30,  {"Clásico": 59,  "Continental VIP": 98,  "Europa": 98}),
    (35,  {"Clásico": 66,  "Continental VIP": 115, "Europa": 115}),
    (45,  {"Clásico": 71,  "Continental VIP": 138, "Europa": 138}),
    (60,  {"Clásico": 114, "Continental VIP": 190, "Europa": 190}),
    (90,  {"Clásico": 161, "Continental VIP": 264, "Europa": 264}),
    (120, {"Clásico": 228, "Continental VIP": 497, "Europa": 340}),
    (150, {"Clásico": 256, "Continental VIP": 587, "Europa": 410}),
    (180, {"Clásico": 319, "Continental VIP": 675, "Europa": 490}),
    (365, {"Clásico": 520, "Continental VIP": 936, "Europa": 560}),
]

COBERTURAS_LP = {
    "Clásico":         {"med": "US$ 10,000", "pre": "US$ 500", "eq": "US$ 1,200", "can": "US$ 1,000"},
    "Continental VIP": {"med": "US$ 30,000", "pre": "US$ 500", "eq": "US$ 2,000", "can": "US$ 2,000"},
    "Europa":          {"med": "€ 40,000",   "pre": "€ 500",   "eq": "€ 1,200",   "can": "€ 1,000"},
}

# --- TARIFARIO PACÍFICO (PRIMA BASE POR DÍA CON IGV EN US$) ---
TARIFAS_PAC = {
    "AMÉRICA LATINA": {
        "0-69":  {"1-30": (3.37, 5.67, 6.21), "31-60": (3.27, 5.67, 6.21), "61-90": (3.20, 4.52, 5.18)},
        "70-74": {"1-30": (3.37, 5.67, 6.21), "31-60": (3.27, 5.67, 6.21), "61-90": (3.20, 4.52, 5.18)},
        "75+":   {"1-30": (5.05, 8.50, 9.32), "31-60": (5.05, 8.28, 9.32), "61-90": (4.80, 6.78, 7.76)},
    },
    "EUROPA": {
        "0-69":  {"1-30": (4.05, 6.34, 7.04), "31-60": (3.92, 6.33, 7.04), "61-90": (3.84, 5.05, 5.87)},
        "70-74": {"1-30": (4.05, 6.34, 7.04), "31-60": (3.92, 6.34, 7.04), "61-90": (3.84, 5.05, 5.87)},
        "75+":   {"1-30": (6.07, 9.55, 10.56), "31-60": (6.07, 8.28, 9.55), "61-90": (5.76, 7.59, 8.80)},
    },
    "RESTO DEL MUNDO": {
        "0-69":  {"1-30": (3.37, 6.26, 7.45), "31-60": (3.27, 6.26, 7.36), "61-90": (3.20, 4.99, 5.52)},
        "70-74": {"1-30": (3.37, 6.26, 7.45), "31-60": (3.27, 6.26, 7.36), "61-90": (3.20, 4.99, 5.52)},
        "75+":   {"1-30": (5.05, 9.38, 11.18), "31-60": (5.05, 8.28, 9.55), "61-90": (4.80, 7.48, 8.28)},
    },
    "USA & CANADÁ": {
        "0-69":  {"1-30": (4.05, 6.26, 7.74), "31-60": (3.92, 6.26, 7.36), "61-90": (3.84, 4.99, 5.73)},
        "70-74": {"1-30": (4.05, 6.26, 7.74), "31-60": (3.92, 6.26, 7.74), "61-90": (3.84, 4.99, 5.73)},
        "75+":   {"1-30": (6.07, 9.38, 11.61), "31-60": (6.07, 8.28, 9.55), "61-90": (5.76, 7.48, 8.60)},
    },
}

COBERTURAS_PAC = {
    "AMÉRICA LATINA": {
        "Económico": {"med": "US$ 10,000", "pre": "US$ 300", "eq": "US$ 600",   "can": "US$ 300"},
        "Básico":    {"med": "US$ 15,000", "pre": "US$ 300", "eq": "US$ 1,200", "can": "US$ 300"},
        "Plus":      {"med": "US$ 35,000", "pre": "US$ 300", "eq": "US$ 1,200", "can": "US$ 300"},
    },
    "EUROPA": {
        "Económico": {"med": "US$ 30,000", "pre": "US$ 500", "eq": "US$ 800",   "can": "US$ 500"},
        "Básico":    {"med": "US$ 35,000", "pre": "US$ 500", "eq": "US$ 1,200", "can": "US$ 500"},
        "Plus":      {"med": "US$ 60,000", "pre": "US$ 500", "eq": "US$ 1,200", "can": "US$ 800"},
    },
    "RESTO DEL MUNDO": {
        "Económico": {"med": "US$ 10,000", "pre": "US$ 500",   "eq": "US$ 600",   "can": "US$ 300"},
        "Básico":    {"med": "US$ 30,000", "pre": "US$ 500",   "eq": "US$ 1,200", "can": "US$ 500"},
        "Plus":      {"med": "US$ 50,000", "pre": "US$ 1,000", "eq": "US$ 1,200", "can": "US$ 1,000"},
    },
    "USA & CANADÁ": {
        "Económico": {"med": "US$ 20,000", "pre": "US$ 500", "eq": "US$ 800",   "can": "US$ 500"},
        "Básico":    {"med": "US$ 30,000", "pre": "US$ 500", "eq": "US$ 1,500", "can": "US$ 500"},
        "Plus":      {"med": "US$ 50,000", "pre": "US$ 500", "eq": "US$ 1,500", "can": "US$ 1,000"},
    },
}
def normalizar_txt(texto):
    if pd.isna(texto):
        return ""
    t = str(texto).strip().upper()
    return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))

def get_mes_actual():
    mes_num = obtener_hora_peru().month
    meses = {
        1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril",
        5: "Mayo", 6: "Junio", 7: "Julio", 8: "Agosto",
        9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre"
    }
    return meses[mes_num]

def cargar_descuentos_excel(zona_actual):
    descuentos = {
        ("La Positiva", "Clásico"): 0,
        ("La Positiva", "Continental VIP"): 0,
        ("La Positiva", "Europa"): 0,
        ("Pacífico", "Económico"): 0,
        ("Pacífico", "Básico"): 0,
        ("Pacífico", "Plus"): 0,
    }
    if not os.path.exists("campanas_viaje.xlsx"):
        return descuentos
    try:
        df_c = pd.read_excel("campanas_viaje.xlsx", engine="openpyxl")
        df_c.columns = df_c.columns.str.strip()
        zona_norm = normalizar_txt(zona_actual)
        mes_hoy_norm = normalizar_txt(get_mes_actual())

        for _, row in df_c.iterrows():
            # Validar Mes (acepta "TODOS", el mes exacto o varios separados por coma)
            mes_celda = normalizar_txt(row.get("Mes", "TODOS")).replace("SETIEMBRE", "SEPTIEMBRE")
            meses_lista = [m.strip() for m in re.split(r"[,;/]", mes_celda) if m.strip()]
            if "TODOS" not in meses_lista and mes_hoy_norm not in meses_lista:
                continue

            # Validar Zona
            z_fila = normalizar_txt(row.get("Zona", "TODOS"))
            if z_fila not in ("TODOS", "", zona_norm):
                continue

            cia_norm = normalizar_txt(row.get("Aseguradora", ""))
            plan_norm = normalizar_txt(row.get("Plan", ""))
            try:
                pct = int(float(row.get("Porcentaje_Descuento", 0)))
            except Exception:
                pct = 0

            for (cia_k, plan_k) in list(descuentos.keys()):
                if normalizar_txt(cia_k) == cia_norm and normalizar_txt(plan_k) == plan_norm:
                    descuentos[(cia_k, plan_k)] = pct
    except Exception as e:
        st.warning(f"No se pudo leer campanas_viaje.xlsx: {e}")
    return descuentos
    
    # --- FUNCIONES DE CÁLCULO ---
def cotizar_viaje(pais, dias, edades, descuentos):
    zona_pac = PAISES_DESTINO[pais]
    es_schengen = pais in PAISES_SCHENGEN
    resultados = []

    # 1. LA POSITIVA (Máximo 365 días, límite edad 85 años)
    if dias <= 365 and all(e <= 85 for e in edades):
        tarifa_tramo = next(t for max_d, t in TARIFAS_LP if dias <= max_d)
        planes_lp = ["Europa"] if es_schengen else ["Clásico", "Continental VIP"]
        for plan in planes_lp:
            prima_base = 0.0
            for e in edades:
                p_ind = tarifa_tramo[plan]
                if 76 <= e <= 85:
                    p_ind *= 1.50  # Recargo 50% mayores de 76 a 85 años
                prima_base += p_ind
            dscto = descuentos.get(("La Positiva", plan), 0)
            prima_final = prima_base * (1 - dscto / 100.0)
            cob = COBERTURAS_LP[plan]
            resultados.append({
                "ID": f"LP_{plan}",
                "Aseguradora": "La Positiva",
                "Plan": f"Plan {plan}",
                "Gastos_Medicos": cob["med"],
                "Preexistentes": cob["pre"],
                "Equipaje": cob["eq"],
                "Cancelacion": cob["can"],
                "Prima_Base": round(prima_base, 2),
                "Descuento_%": dscto,
                "Prima_Final": round(prima_final, 2)
            })

    # 2. PACÍFICO (Mínimo facturable 5 días, máximo 90 días)
    if dias <= 90:
        dias_cobro = max(dias, 5)
        tramo_dias = "1-30" if dias_cobro <= 30 else ("31-60" if dias_cobro <= 60 else "61-90")
        nombres_pac = ["Económico", "Básico", "Plus"]
        for idx, plan in enumerate(nombres_pac):
            prima_base = 0.0
            for e in edades:
                tramo_edad = "0-69" if e <= 69 else ("70-74" if e <= 74 else "75+")
                tarifa_diaria = TARIFAS_PAC[zona_pac][tramo_edad][tramo_dias][idx]
                prima_base += tarifa_diaria * dias_cobro
            dscto = descuentos.get(("Pacífico", plan), 0)
            prima_final = prima_base * (1 - dscto / 100.0)
            cob = COBERTURAS_PAC[zona_pac][plan]
            resultados.append({
                "ID": f"PAC_{plan}",
                "Aseguradora": "Pacífico",
                "Plan": f"{plan} ({zona_pac.title()})",
                "Gastos_Medicos": cob["med"],
                "Preexistentes": cob["pre"],
                "Equipaje": cob["eq"],
                "Cancelacion": cob["can"],
                "Prima_Base": round(prima_base, 2),
                "Descuento_%": dscto,
                "Prima_Final": round(prima_final, 2)
            })

    df = pd.DataFrame(resultados)
    if not df.empty:
        df = df.sort_values(by="Prima_Final", ascending=True).reset_index(drop=True)
    return df

# ==========================================
# INTERFAZ DE USUARIO
# ==========================================
origen_url = st.query_params.get("origen", "")
if origen_url != "web":
    if os.path.exists("logo_web.png"):
        c_l1, c_l2, c_l3 = st.columns([1.2, 1.6, 1.2])
        with c_l2:
            st.image("logo_web.png", use_container_width=True)

    st.markdown("""
        <div style="text-align: center; padding: 10px 0px 18px 0px;">
            <h1 style="color: #03318e; font-size: 2.1rem; font-weight: 800; line-height: 1.2; margin-bottom: 10px;">
                El mismo seguro de viaje. Mejor tarifa.<br>Asesoría privada gratuita.
            </h1>
            <p style="color: #3c3c3c; font-size: 1.05rem; margin: 0;">
                Comparamos planes internacionales de <b>Pacífico y La Positiva</b> con respaldo médico 24/7 y descuentos de agencia.
            </p>
        </div>
    """, unsafe_allow_html=True)

    c_t1, c_t2, c_t3 = st.columns(3)
    with c_t1:
        st.markdown("<div class='yq-card'><div class='yq-card-title'>Respaldo SBS</div><div class='yq-card-text'>Corredores oficiales y regulados</div></div>", unsafe_allow_html=True)
    with c_t2:
        st.markdown("<div class='yq-card'><div class='yq-card-title'>Tarifas Preferenciales</div><div class='yq-card-text'>Descuentos adicionales de agencia</div></div>", unsafe_allow_html=True)
    with c_t3:
        st.markdown("<div class='yq-card'><div class='yq-card-title'>Asistencia 24/7</div><div class='yq-card-text'>Acompañamiento en emergencias en el exterior</div></div>", unsafe_allow_html=True)
    st.divider()

if es_admin:
    st.success("Modo Administrador / Asesor Activo")

st.markdown("<h3 style='color: #03318e; font-weight: 700; margin-bottom: 10px;'>1. Datos de Contacto</h3>", unsafe_allow_html=True)

# --- 1. DATOS PERSONALES ---
st.subheader("1. Datos de Contacto")
col_p1, col_p2, col_p3 = st.columns(3)
with col_p1:
    nombre = st.text_input("Nombre y Apellido *", placeholder="Ej. Juan Pérez")
with col_p2:
    celular = st.text_input("Celular / WhatsApp *", max_chars=9, placeholder="Ej. 999888777")
with col_p3:
    correo = st.text_input("Correo Electrónico *", placeholder="cliente@correo.com")

# --- 2. DETALLES DEL VIAJE ---
st.markdown("<h3 style='color: #03318e; font-weight: 700; margin-top: 15px;'>2. Detalles del Viaje</h3>", unsafe_allow_html=True)
col_v1, col_v2, col_v3 = st.columns(3)
with col_v1:
    pais = st.selectbox("País de Destino *", sorted(PAISES_DESTINO.keys()), index=sorted(PAISES_DESTINO.keys()).index("Estados Unidos"))
with col_v2:
    fecha_salida = st.date_input(
        "Fecha de Salida *",
        value=date.today() + timedelta(days=7),
        min_value=date.today(),
        format="DD/MM/YYYY"
    )
with col_v3:
    fecha_retorno = st.date_input(
        "Fecha de Retorno *",
        value=date.today() + timedelta(days=14),
        min_value=fecha_salida,
        format="DD/MM/YYYY"
    )

dias_viaje = (fecha_retorno - fecha_salida).days + 1
st.caption(f"🗓️ Duración calculada: **{dias_viaje} días** | Zona detectada: **{PAISES_DESTINO[pais]}**" + (" (Espacio Schengen 🇪🇺)" if pais in PAISES_SCHENGEN else ""))

# --- 3. ASEGURADOS (EDADES DINÁMICAS) ---
st.markdown("<h3 style='color: #03318e; font-weight: 700; margin-top: 15px;'>3. Asegurados</h3>", unsafe_allow_html=True)
col_btn1, col_btn2, _ = st.columns([1.2, 1.2, 2])
with col_btn1:
    if st.button("➕ Agregar Persona", use_container_width=True):
        st.session_state["edades_viajeros"].append(30)
        st.rerun()
with col_btn2:
    if len(st.session_state["edades_viajeros"]) > 1:
        if st.button("➖ Quitar Última", use_container_width=True):
            st.session_state["edades_viajeros"].pop()
            st.rerun()

cols_edades = st.columns(min(len(st.session_state["edades_viajeros"]), 4))
nuevas_edades = []
for i, edad_actual in enumerate(st.session_state["edades_viajeros"]):
    with cols_edades[i % 4]:
        ed = st.number_input(f"Edad Viajero {i+1}", min_value=0, max_value=99, value=edad_actual, key=f"edad_v_{i}")
        nuevas_edades.append(ed)
st.session_state["edades_viajeros"] = nuevas_edades

# --- CAMPAÑAS DE DESCUENTO (LEÍDAS DESDE EXCEL + EDITABLE POR ADMIN) ---
mes_actual = get_mes_actual()
descuentos_campana = cargar_descuentos_excel(PAISES_DESTINO[pais])

if es_admin:
    with st.expander(f"Campañas {mes_actual} (Cargadas desde Excel - Modo Admin)"):
        st.write("Valores precargados desde **campanas_viaje.xlsx**. Puedes ajustarlos manualmente para esta cotización:")
        c_d1, c_d2 = st.columns(2)
        with c_d1:
            st.markdown("**La Positiva**")
            for p in ["Clásico", "Continental VIP", "Europa"]:
                val_ini = descuentos_campana[("La Positiva", p)]
                descuentos_campana[("La Positiva", p)] = st.number_input(
                    f"LP {p} (%)", 0, 80, value=val_ini, key=f"dscto_lp_{p}_{PAISES_DESTINO[pais]}"
                )
        with c_d2:
            st.markdown("**Pacífico**")
            for p in ["Económico", "Básico", "Plus"]:
                val_ini = descuentos_campana[("Pacífico", p)]
                descuentos_campana[("Pacífico", p)] = st.number_input(
                    f"Pacífico {p} (%)", 0, 80, value=val_ini, key=f"dscto_pac_{p}_{PAISES_DESTINO[pais]}"
                )

st.divider()

# --- BOTÓN PRINCIPAL DE COTIZACIÓN ---
if st.button("Generar Propuesta", type="primary", use_container_width=True):
    celular_limpio = "".join(filter(str.isdigit, str(celular))) if celular else ""
    correo_limpio = str(correo).strip() if correo else ""

    if es_cliente and not nombre.strip():
        st.error("Por favor ingresa tu Nombre y Apellido para personalizar tu cotización.")
    elif es_cliente and (len(celular_limpio) != 9 or not celular_limpio.startswith("9")):
        st.error("Por favor ingresa un número de celular válido de 9 dígitos que empiece con 9 (Ej: 999888777).")
    elif es_cliente and (not correo_limpio or not re.match(r"^[\w\.-]+@[\w\.-]+\.\w+$", correo_limpio)):
        st.error("Por favor ingresa un correo electrónico válido (Ej: nombre@correo.com).")
    else:
        df_res = cotizar_viaje(pais, dias_viaje, st.session_state["edades_viajeros"], descuentos_campana)
        st.session_state["resultados_viaje"] = df_res
        st.session_state["perfil_viaje"] = {
            "nombre": nombre.strip() or "Cliente",
            "celular": celular,
            "correo": correo,
            "pais": pais,
            "zona_pacifico": PAISES_DESTINO[pais],
            "salida": fecha_salida.strftime("%d/%m/%Y"),
            "retorno": fecha_retorno.strftime("%d/%m/%Y"),
            "dias": dias_viaje,
            "edades": list(st.session_state["edades_viajeros"])
        }
        
        if not df_res.empty:
            st.session_state["folio_viaje"] += 1
            ahora = obtener_hora_peru()
            mejor = df_res.iloc[0]
            hubo_campana = "Sí" if any(v > 0 for v in descuentos_campana.values()) else "No"
            fila = [
                ahora.strftime("%d/%m/%Y"),
                ahora.strftime("%H:%M:%S"),
                f"VJ-{st.session_state['folio_viaje']:04d}",
                "Admin" if es_admin else "Cliente",
                nombre.strip() or "Cliente",
                str(celular),
                correo,
                pais,
                PAISES_DESTINO[pais],
                fecha_salida.strftime("%d/%m/%Y"),
                fecha_retorno.strftime("%d/%m/%Y"),
                dias_viaje,
                len(st.session_state["edades_viajeros"]),
                ", ".join(map(str, st.session_state["edades_viajeros"])),
                mejor["Aseguradora"],
                mejor["Plan"],
                float(mejor["Prima_Final"]),
                hubo_campana
            ]
            guardar_en_sheets(fila)
# ==========================================
# MOSTRAR RESULTADOS
# ==========================================
res = st.session_state.get("resultados_viaje")
if res is not None:
    if res.empty:
        st.error("No se encontraron planes disponibles para la combinación de días y edades ingresada.")
    else:
        perfil = st.session_state["perfil_viaje"]
        if perfil["dias"] > 90:
            st.info("ℹ️ Para viajes mayores a 90 días, se muestran únicamente los planes anuales/largos de **La Positiva**.")
        if any(e > 85 for e in perfil["edades"]):
            st.info("ℹ️ Para viajeros mayores de 85 años, se muestran los planes de **Pacífico Seguros**.")

        st.markdown("<h3 style='color: #03318e; font-weight: 700; margin-top: 15px;'>Comparativa de Planes Disponibles</h3>", unsafe_allow_html=True)
        df_vista = res[["Aseguradora", "Plan", "Gastos_Medicos", "Preexistentes", "Equipaje", "Cancelacion", "Prima_Final"]].copy()
        df_vista.columns = ["Aseguradora", "Plan", "Asist. Médica", "Preexist.", "Equipaje", "Cancelación", "Total (US$)"]
        st.dataframe(df_vista, use_container_width=True, hide_index=True)

        # --- CONFIGURACIÓN DEL PDF (MODO ADMIN) ---
        if es_admin:
            st.divider()
            st.subheader("⚙️ Configuración del PDF (Asesor)")
            st.write("Desmarca los planes que **NO** deseas incluir en el PDF final:")
            op = {f"{r['Aseguradora']} - {r['Plan']} (US$ {r['Prima_Final']:,.2f})": r['ID'] for _, r in res.iterrows()}
            planes_sel = []
            for i, opcion in enumerate(op.keys()):
                if st.checkbox(opcion, value=True, key=f"pdf_chk_v_{i}"):
                    planes_sel.append(opcion)

            if not planes_sel:
                st.warning("⚠️ Debes dejar marcado al menos un plan para generar el PDF.")
            else:
                ids_sel = [op[p] for p in planes_sel]
                res_filtrado = res[res["ID"].isin(ids_sel)]
                txt_motivo = f"Considerando tu viaje a {perfil['pais']} por {perfil['dias']} días, esta opción ofrece la mejor relación entre cobertura médica internacional y tarifa preferencial."
                sel_rec = st.radio("¿Qué plan deseas resaltar con la estrella (⭐)?", planes_sel)
                razon = st.text_area("Motivo (Análisis del Experto):", value=txt_motivo)

                if st.button("📄 Generar PDF Personalizado", type="secondary"):
                    st.session_state["folio_viaje"] += 1
                    pdf_bytes = generar_pdf_viajes(perfil, res_filtrado, op[sel_rec], razon, st.session_state["folio_viaje"])
                    nom_clean = perfil["nombre"].split()[0]
                    st.download_button("📥 Descargar PDF", pdf_bytes, f"COTIVIAJE_{nom_clean}.pdf", "application/pdf", use_container_width=True)

        # --- ACCIONES PARA CLIENTE ---
        else:
            mejor_fila = res.iloc[0]
            txt_auto = f"Esta opción destaca por ofrecer la tarifa más competitiva para tu viaje a {perfil['pais']} ({perfil['dias']} días) con respaldo médico internacional inmediato."
            pdf_cli = generar_pdf_viajes(perfil, res, mejor_fila["ID"], txt_auto, 101)

            msg_wa = f"Hola YQ Corredores, soy {perfil['nombre']}. Acabo de cotizar mi Seguro de Viaje a {perfil['pais']} ({perfil['dias']} días, {len(perfil['edades'])} viajero(s)) y deseo contratar."
            link_wa = f"https://wa.me/51906462225?text={urllib.parse.quote(msg_wa)}"

            col_a1, col_a2 = st.columns(2)
            with col_a1:
                st.link_button("📲 CONTRATAR VÍA WHATSAPP", link_wa, type="primary", use_container_width=True)
            with col_a2:
                st.download_button("📄 DESCARGAR COTIZACIÓN PDF", pdf_cli, f"COTIVIAJE_{perfil['nombre'].split()[0]}.pdf", "application/pdf", use_container_width=True)

# --- CIERRE HUMANO (SALVAVIDAS UX) ---
if st.session_state.get("resultados_viaje") is None:
    st.divider()
    st.write("💡 **¿Tienes dudas sobre los requisitos de tu destino o coberturas Schengen?**")
    st.write("Nuestro equipo de asesores te ayuda a elegir el plan exacto para tu viaje sin costo adicional.")
    enlace_ayuda = f"https://wa.me/51906462225?text={urllib.parse.quote('Hola. Estoy en el cotizador de Seguro de Viaje y necesito asesoría.')}"
    st.markdown(f"""
        <a href='{enlace_ayuda}' target='_blank' style='display: flex; align-items: center; justify-content: center; width: 100%; height: 48px; background-color: #25D366; color: white; border-radius: 8px; text-decoration: none; font-weight: bold; font-family: sans-serif;'>
            💬 Chatear con un experto
        </a>
    """, unsafe_allow_html=True)

# --- PANEL VISUAL DEL ASESOR (AL FINAL DE LA PÁGINA) ---
st.markdown("<br><br>", unsafe_allow_html=True)
with st.expander("🛡️ Acceso Interno YQ (Solo Empleados)"):
    st.text_input("Código de Autorización", type="password", placeholder="Ingresa clave", key="clave_admin")
    if es_admin:
        st.success("✅ Modo Corredor Activado. Sube al inicio para gestionar campañas y personalizar el PDF.")
        if st.button("📊 Cargar Historial de Viajes"):
            df_hist = descargar_historial_sheets()
            if not df_hist.empty:
                st.dataframe(df_hist, use_container_width=True)
                csv = df_hist.to_csv(index=False).encode("utf-8-sig")
                st.download_button("📥 Descargar CSV", csv, "Cotizaciones_Viaje.csv", "text/csv")
            else:
                st.info("Aún no hay registros en Cotizaciones_Viaje.")
        if st.button("Inspeccionar campos PDF La Positiva"):
            from pypdf import PdfReader
            for arch in ["solicitud_lp_individual.pdf", "solicitud_lp_multiples.pdf"]:
                if os.path.exists(arch):
                    reader = PdfReader(arch)
                    campos = reader.get_fields()
                    st.write(f"**{arch}** — Campos detectados: {len(campos) if campos else 0}")
                    if campos:
                        st.code("\n".join(list(campos.keys())))
