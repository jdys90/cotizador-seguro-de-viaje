import os
import urllib.parse
from io import BytesIO
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image as ImageRL, PageBreak
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

# ==============================================================================
# BASE DETALLADA DE COBERTURAS PARA MATRIZ VERTICAL (PÁGINA 2)
# ==============================================================================
DETALLE_LP = {
    "LP_Clásico": {
        "med_enf": "US$ 10,000", "med_acc": "US$ 10,000", "preex": "US$ 500",
        "odonto": "US$ 500 ($100/diente)", "meds": "Hosp: $500 / Amb: $250",
        "hotel": "US$ 100/día (máx. 10d)", "fam": "Pasaje + $75/día (10d)",
        "repat_san": "US$ 10,000", "deportes": "No aplica", "embarazo": "No aplica",
        "equipaje": "US$ 1,200 ($50/kg)", "demora_eq": "No aplica",
        "cancelacion": "US$ 1,000", "retraso": "US$ 100/día (máx. 5d)",
        "pasaporte": "US$ 60/día (máx. 3d)", "juridica": "US$ 2,000",
        "muerte": "US$ 50,000", "invalidez": "US$ 50,000", "repat_fun": "US$ 5,000"
    },
    "LP_Continental VIP": {
        "med_enf": "US$ 30,000", "med_acc": "US$ 20,000", "preex": "US$ 500",
        "odonto": "US$ 500 ($100/diente)", "meds": "Hosp: $1,000 / Amb: $500",
        "hotel": "US$ 100/día (máx. 10d)", "fam": "Pasaje + $75/día (10d)",
        "repat_san": "US$ 15,000", "deportes": "No aplica", "embarazo": "No aplica",
        "equipaje": "US$ 2,000 ($50/kg)", "demora_eq": "No aplica",
        "cancelacion": "US$ 2,000", "retraso": "US$ 250/día (máx. 5d)",
        "pasaporte": "US$ 60/día (máx. 3d)", "juridica": "US$ 4,000",
        "muerte": "US$ 100,000", "invalidez": "US$ 100,000", "repat_fun": "US$ 10,000"
    },
    "LP_Europa": {
        "med_enf": "€ 40,000", "med_acc": "€ 40,000", "preex": "€ 500",
        "odonto": "€ 500 (€100/diente)", "meds": "Hosp: €1,500 / Amb: €600",
        "hotel": "€ 100/día (máx. 10d)", "fam": "Pasaje + €80/día (10d)",
        "repat_san": "€ 30,000", "deportes": "No aplica", "embarazo": "No aplica",
        "equipaje": "€ 1,200 (€50/kg)", "demora_eq": "No aplica",
        "cancelacion": "€ 1,000", "retraso": "€ 100/día (máx. 5d)",
        "pasaporte": "€ 60/día (máx. 3d)", "juridica": "€ 2,000",
        "muerte": "€ 50,000", "invalidez": "€ 50,000", "repat_fun": "€ 30,000"
    }
}

DETALLE_PAC = {
    "AMÉRICA LATINA": {
        "PAC_Económico": {
            "med_enf": "US$ 10,000", "med_acc": "Incluido en Asist. Méd.", "preex": "US$ 300",
            "odonto": "US$ 300", "meds": "Incluido", "hotel": "US$ 400",
            "fam": "Pasaje + $400 (5d)", "repat_san": "Incluido", "deportes": "No aplica",
            "embarazo": "No aplica", "equipaje": "US$ 600", "demora_eq": "US$ 200 (36h)",
            "cancelacion": "US$ 300", "retraso": "US$ 300", "pasaporte": "Asistencia incl.",
            "juridica": "US$ 3,500", "muerte": "US$ 10,000", "invalidez": "Según póliza", "repat_fun": "US$ 10,000"
        },
        "PAC_Básico": {
            "med_enf": "US$ 15,000", "med_acc": "Incluido en Asist. Méd.", "preex": "US$ 300",
            "odonto": "US$ 300", "meds": "Amb: $300 / Hosp: Incl.", "hotel": "US$ 1,000 ($200/d)",
            "fam": "Pasaje + $1,000 (5d)", "repat_san": "Incluido", "deportes": "US$ 500",
            "embarazo": "US$ 300", "equipaje": "US$ 1,200 ($50/kg)", "demora_eq": "US$ 200 (36h)",
            "cancelacion": "US$ 300", "retraso": "US$ 300", "pasaporte": "Asistencia incl.",
            "juridica": "US$ 3,500", "muerte": "US$ 10,000", "invalidez": "Según póliza", "repat_fun": "US$ 10,000"
        },
        "PAC_Plus": {
            "med_enf": "US$ 35,000", "med_acc": "Incluido en Asist. Méd.", "preex": "US$ 300",
            "odonto": "US$ 300", "meds": "Amb: $300 / Hosp: Incl.", "hotel": "US$ 1,000 ($200/d)",
            "fam": "Pasaje I/V + $1,000", "repat_san": "Incluido", "deportes": "US$ 500",
            "embarazo": "US$ 300", "equipaje": "US$ 1,200 ($50/kg)", "demora_eq": "US$ 200 (36h)",
            "cancelacion": "US$ 300", "retraso": "US$ 300", "pasaporte": "Asistencia incl.",
            "juridica": "US$ 3,500", "muerte": "US$ 20,000", "invalidez": "Según póliza", "repat_fun": "US$ 10,000"
        },
    },
    "EUROPA": {
        "PAC_Económico": {
            "med_enf": "US$ 30,000", "med_acc": "Incluido en Asist. Méd.", "preex": "US$ 500",
            "odonto": "US$ 500", "meds": "Incluido", "hotel": "US$ 800",
            "fam": "Pasaje + $800 (5d)", "repat_san": "Incluido", "deportes": "No aplica",
            "embarazo": "No aplica", "equipaje": "US$ 800", "demora_eq": "US$ 500 (36h)",
            "cancelacion": "US$ 500", "retraso": "US$ 500", "pasaporte": "Asistencia incl.",
            "juridica": "US$ 4,000", "muerte": "US$ 10,000", "invalidez": "Según póliza", "repat_fun": "US$ 20,000"
        },
        "PAC_Básico": {
            "med_enf": "US$ 35,000", "med_acc": "Incluido en Asist. Méd.", "preex": "US$ 500",
            "odonto": "US$ 500", "meds": "Amb: $500 / Hosp: Incl.", "hotel": "US$ 1,000 ($200/d)",
            "fam": "Pasaje I/V + $1,000", "repat_san": "Incluido", "deportes": "US$ 500",
            "embarazo": "US$ 300", "equipaje": "US$ 1,200 ($50/kg)", "demora_eq": "US$ 200 (36h)",
            "cancelacion": "US$ 500", "retraso": "US$ 500", "pasaporte": "Asistencia incl.",
            "juridica": "US$ 4,000", "muerte": "US$ 10,000", "invalidez": "Según póliza", "repat_fun": "US$ 45,000"
        },
        "PAC_Plus": {
            "med_enf": "US$ 60,000", "med_acc": "Incluido en Asist. Méd.", "preex": "US$ 500",
            "odonto": "US$ 500", "meds": "Amb: $500 / Hosp: Incl.", "hotel": "US$ 1,000 ($200/d)",
            "fam": "Pasaje I/V + $1,000", "repat_san": "Incluido", "deportes": "US$ 500",
            "embarazo": "US$ 300", "equipaje": "US$ 1,200 ($50/kg)", "demora_eq": "US$ 200 (36h)",
            "cancelacion": "US$ 800", "retraso": "US$ 800", "pasaporte": "Asistencia incl.",
            "juridica": "US$ 4,000", "muerte": "US$ 10,000", "invalidez": "Según póliza", "repat_fun": "US$ 60,000"
        },
    },
    "RESTO DEL MUNDO": {
        "PAC_Económico": {
            "med_enf": "US$ 10,000", "med_acc": "Incluido en Asist. Méd.", "preex": "US$ 500",
            "odonto": "US$ 500", "meds": "Incluido", "hotel": "US$ 400",
            "fam": "Pasaje + $400 (5d)", "repat_san": "Incluido", "deportes": "No aplica",
            "embarazo": "No aplica", "equipaje": "US$ 600", "demora_eq": "US$ 200 (36h)",
            "cancelacion": "US$ 300", "retraso": "US$ 300", "pasaporte": "Asistencia incl.",
            "juridica": "US$ 8,000", "muerte": "US$ 10,000", "invalidez": "Según póliza", "repat_fun": "US$ 10,000"
        },
        "PAC_Básico": {
            "med_enf": "US$ 30,000", "med_acc": "Incluido en Asist. Méd.", "preex": "US$ 500",
            "odonto": "US$ 500", "meds": "Amb: $500 / Hosp: Incl.", "hotel": "US$ 1,000 ($200/d)",
            "fam": "Pasaje I/V + $1,000", "repat_san": "Incluido", "deportes": "US$ 500",
            "embarazo": "US$ 300", "equipaje": "US$ 1,200 ($50/kg)", "demora_eq": "US$ 200 (36h)",
            "cancelacion": "US$ 500", "retraso": "US$ 500", "pasaporte": "Asistencia incl.",
            "juridica": "US$ 8,000", "muerte": "US$ 10,000", "invalidez": "Según póliza", "repat_fun": "US$ 25,000"
        },
        "PAC_Plus": {
            "med_enf": "US$ 50,000", "med_acc": "Incluido en Asist. Méd.", "preex": "US$ 1,000",
            "odonto": "US$ 500", "meds": "Amb: $1,000 / Hosp: Incl.", "hotel": "US$ 1,000 ($200/d)",
            "fam": "Pasaje I/V + $1,000", "repat_san": "Incluido", "deportes": "US$ 500",
            "embarazo": "US$ 300", "equipaje": "US$ 1,200 ($50/kg)", "demora_eq": "US$ 500 (36h)",
            "cancelacion": "US$ 1,000", "retraso": "US$ 1,000", "pasaporte": "Asistencia incl.",
            "juridica": "US$ 10,000", "muerte": "US$ 10,000", "invalidez": "Según póliza", "repat_fun": "US$ 40,000"
        },
    },
    "USA & CANADÁ": {
        "PAC_Económico": {
            "med_enf": "US$ 20,000", "med_acc": "Incluido en Asist. Méd.", "preex": "US$ 500",
            "odonto": "US$ 500", "meds": "Incluido", "hotel": "US$ 800",
            "fam": "Pasaje + $800 (5d)", "repat_san": "Incluido", "deportes": "No aplica",
            "embarazo": "No aplica", "equipaje": "US$ 800", "demora_eq": "US$ 500 (36h)",
            "cancelacion": "US$ 500", "retraso": "US$ 500", "pasaporte": "Asistencia incl.",
            "juridica": "US$ 9,000", "muerte": "US$ 10,000", "invalidez": "Según póliza", "repat_fun": "US$ 20,000"
        },
        "PAC_Básico": {
            "med_enf": "US$ 30,000", "med_acc": "Incluido en Asist. Méd.", "preex": "US$ 500",
            "odonto": "US$ 500", "meds": "Amb: $500 / Hosp: Incl.", "hotel": "US$ 1,000 ($200/d)",
            "fam": "Pasaje I/V + $1,000", "repat_san": "Incluido", "deportes": "US$ 500",
            "embarazo": "US$ 300", "equipaje": "US$ 1,500 ($50/kg)", "demora_eq": "US$ 500 (36h)",
            "cancelacion": "US$ 500", "retraso": "US$ 500", "pasaporte": "Asistencia incl.",
            "juridica": "US$ 9,000", "muerte": "US$ 10,000", "invalidez": "Según póliza", "repat_fun": "US$ 30,000"
        },
        "PAC_Plus": {
            "med_enf": "US$ 50,000", "med_acc": "Incluido en Asist. Méd.", "preex": "US$ 500",
            "odonto": "US$ 800", "meds": "Amb: $800 / Hosp: Incl.", "hotel": "US$ 1,000 ($200/d)",
            "fam": "Pasaje I/V + $1,000", "repat_san": "Incluido", "deportes": "US$ 500",
            "embarazo": "US$ 300", "equipaje": "US$ 1,500 ($50/kg)", "demora_eq": "US$ 500 (36h)",
            "cancelacion": "US$ 1,000", "retraso": "US$ 1,000", "pasaporte": "Asistencia incl.",
            "juridica": "US$ 10,000", "muerte": "US$ 10,000", "invalidez": "Según póliza", "repat_fun": "US$ 30,000"
        },
    }
}


def _obtener_logo(aseguradora, ancho_cm=2.6, alto_cm=0.85):
    mapa = {
        "Pacífico": "logo_pacifico.png",
        "La Positiva": "logo_la_positiva.png",
    }
    ruta = mapa.get(aseguradora, "")
    if ruta and os.path.exists(ruta):
        return ImageRL(ruta, width=ancho_cm * cm, height=alto_cm * cm, kind="proportional")
    return None


def _obtener_detalle(row_id, zona_pacifico, hay_mayor_75):
    if row_id in DETALLE_LP:
        d = dict(DETALLE_LP[row_id])
        if hay_mayor_75:
            d["muerte"] = "No aplica (>75 años)"
            if row_id != "LP_Europa":
                d["med_enf"] += " (50% >75a)"
                d["preex"] += " (50% >75a)"
        return d
    return DETALLE_PAC.get(zona_pacifico, {}).get(row_id, {})


def generar_pdf_viajes(perfil, df_res, id_recomendado, motivo_experto, folio):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=1.4 * cm, leftMargin=1.4 * cm,
        topMargin=1.2 * cm, bottomMargin=1.2 * cm
    )

    AZUL_CORP = colors.HexColor("#03318e")
    VERDE_TEAL = colors.HexColor("#089685")
    AZUL_CLARO = colors.HexColor("#F4F8FF")
    GRIS_FONDO = colors.HexColor("#F8F9FA")
    BORDE_SUAVE = colors.HexColor("#D0D7DE")

    styles = getSampleStyleSheet()
    st_tit = ParagraphStyle("Tit", parent=styles["Heading1"], fontSize=13.5, leading=16, textColor=AZUL_CORP, alignment=1)
    st_sub = ParagraphStyle("Sub", parent=styles["Heading2"], fontSize=10, textColor=AZUL_CORP, spaceBefore=6, spaceAfter=4)
    st_norm = ParagraphStyle("Norm", parent=styles["Normal"], fontSize=8, leading=10.5, textColor=colors.HexColor("#333333"))
    st_td = ParagraphStyle("TD", parent=styles["Normal"], fontSize=7.8, leading=10, textColor=colors.HexColor("#222222"))
    st_td_c = ParagraphStyle("TDC", parent=st_td, alignment=1)
    st_th = ParagraphStyle("TH", parent=styles["Normal"], fontSize=8, leading=10, textColor=colors.white, fontName="Helvetica-Bold", alignment=1)
    st_mat_lbl = ParagraphStyle("ML", parent=styles["Normal"], fontSize=6.8, leading=8.5, textColor=colors.HexColor("#222222"), fontName="Helvetica-Bold")
    st_mat_val = ParagraphStyle("MV", parent=styles["Normal"], fontSize=6.6, leading=8.5, textColor=colors.HexColor("#333333"), alignment=1)
    st_mat_sec = ParagraphStyle("MS", parent=styles["Normal"], fontSize=7.2, leading=9, textColor=AZUL_CORP, fontName="Helvetica-Bold")

    elements = []
    fecha_hoy = datetime.now().strftime("%d/%m/%Y")
    edades = perfil.get("edades", [])
    hay_mayor_65 = any(e > 65 for e in edades)
    hay_mayor_75 = any(e > 75 for e in edades)
    tiene_lp = any(r["Aseguradora"] == "La Positiva" for _, r in df_res.iterrows())
    tiene_lp_clasico_vip = any(r["ID"] in ("LP_Clásico", "LP_Continental VIP") for _, r in df_res.iterrows())
    tiene_lp_europa = any(r["ID"] == "LP_Europa" for _, r in df_res.iterrows())
    tiene_pac = any(r["Aseguradora"] == "Pacífico" for _, r in df_res.iterrows())

    # ==========================================================================
    # PÁGINA 1: PROPUESTA COMERCIAL (ESTILO SALUD YQ)
    # ==========================================================================
    ruta_logo_yq = "logo.png" if os.path.exists("logo.png") else ("logo_web.png" if os.path.exists("logo_web.png") else "")
    celda_logo_yq = ImageRL(ruta_logo_yq, width=3.2 * cm, height=1.5 * cm, kind="proportional") if ruta_logo_yq else Paragraph("<b>YQ SEGUROS</b>", st_tit)

    header_data = [[
        celda_logo_yq,
        Paragraph("<b>YQ CORREDORES DE SEGUROS</b><br/><font size='10.5'>Propuesta de Seguro de Viaje</font>", st_tit),
        Paragraph(f"<b>Folio:</b> VJ-{folio:04d}<br/><b>Fecha:</b> {fecha_hoy}", ParagraphStyle("FR", parent=st_norm, alignment=2))
    ]]
    t_head = Table(header_data, colWidths=[3.8 * cm, 10.6 * cm, 3.8 * cm])
    t_head.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(t_head)
    elements.append(Spacer(1, 4))

    elements.append(Paragraph(
        "En YQ Corredores de Seguros protegemos cada etapa de tu viaje. Te presentamos esta cotización personalizada con tarifas preferenciales de agencia.",
        st_norm
    ))
    elements.append(Spacer(1, 6))

    # 1. TU VIAJE
    elements.append(Paragraph("TU PERFIL DE VIAJE", st_sub))
    edades_str = ", ".join([f"{e} años" for e in edades])
    datos_viaje = [
        [Paragraph(f"<font color='#03318e'><b>Cliente:</b></font> {perfil['nombre']}", st_td),
         Paragraph(f"<font color='#03318e'><b>Destino:</b></font> {perfil['pais']} ({perfil['zona_pacifico']})", st_td)],
        [Paragraph(f"<font color='#03318e'><b>Fechas:</b></font> Del {perfil['salida']} al {perfil['retorno']} (<b>{perfil['dias']} días</b>)", st_td),
         Paragraph(f"<font color='#03318e'><b>Viajeros ({len(edades)}):</b></font> {edades_str}", st_td)]
    ]
    t_datos = Table(datos_viaje, colWidths=[9.1 * cm, 9.1 * cm])
    t_datos.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, BORDE_SUAVE),
        ("PADDING", (0, 0), (-1, -1), 4),
    ]))
    elements.append(t_datos)
    elements.append(Spacer(1, 7))

    # CAJA GUÍA (ESTILO SALUD)
    guia_txt = (
        "<b>¿CÓMO LEER ESTE DOCUMENTO?</b><br/>"
        "• <b>Inversión:</b> El <b>Precio Regular</b> tachado es la tarifa pública. Tu costo exclusivo es el <b>Final</b> (incluye IGV), y en <font color='#089685'><b>verde</b></font> verás tu ahorro.<br/>"
        "• <b>Acción y Detalle:</b> Haz clic en <font color='#089685'><b>► CONTRATAR</b></font> en el plan de tu preferencia para emitirlo por WhatsApp. En la <b>Página 2</b> encontrarás el comparativo completo de coberturas."
    )
    t_guia = Table([[Paragraph(guia_txt, st_norm)]], colWidths=[18.2 * cm])
    t_guia.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F0F4F8")),
        ("BOX", (0, 0), (-1, -1), 0.6, AZUL_CORP),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(t_guia)
    elements.append(Spacer(1, 8))

    # TABLA PRINCIPAL DE INVERSIÓN (3 COLUMNAS LIMPIAS COMO SALUD)
    tabla_res = [[
        Paragraph("Aseguradora / Plan", st_th),
        Paragraph("Inversión Total (Incluye IGV)", st_th),
        Paragraph("Acción", st_th),
    ]]
    estilos_res = [
        ("BACKGROUND", (0, 0), (-1, 0), AZUL_CORP),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDE_SUAVE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]

    for idx, (_, row) in enumerate(df_res.iterrows(), start=1):
        es_rec = (row["ID"] == id_recomendado)
        celda_plan = []
        if es_rec:
            celda_plan.append(Paragraph("<font color='#C58F00' size='7.5'><b>★ RECOMENDADO</b></font>", st_td_c))

        img_lg = _obtener_logo(row["Aseguradora"], ancho_cm=2.6, alto_cm=0.85)
        if img_lg:
            t_lg = Table([[img_lg]], colWidths=[5.6 * cm])
            t_lg.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("PADDING", (0, 0), (-1, -1), 1)]))
            celda_plan.append(t_lg)
            celda_plan.append(Paragraph(f"<b>{row['Plan']}</b><br/><font size='7' color='#555555'>Asist. Médica: {row['Gastos_Medicos']}</font>", st_td_c))
        else:
            celda_plan.append(Paragraph(f"<b>{row['Aseguradora']}</b><br/>{row['Plan']}<br/><font size='7' color='#555555'>Asist. Médica: {row['Gastos_Medicos']}</font>", st_td_c))

        # Bloque de precios (Precio Regular / Ahorro / Final)
        if row["Descuento_%"] > 0:
            ahorro = row["Prima_Base"] - row["Prima_Final"]
            precio_html = (
                f"<font color='#666666' size='7.8'>Precio Regular: <strike>US$ {row['Prima_Base']:,.2f}</strike></font><br/>"
                f"<font color='#089685' size='8'><b>Ahorro: US$ {ahorro:,.2f} (-{row['Descuento_%']}%)</b></font><br/>"
                f"<font color='#03318e' size='9.5'><b>Final: US$ {row['Prima_Final']:,.2f}</b></font>"
            )
        else:
            precio_html = (
                f"<font color='#666666' size='7.5'>Tarifa Oficial</font><br/>"
                f"<font color='#03318e' size='9.5'><b>Final: US$ {row['Prima_Final']:,.2f}</b></font>"
            )

        # Botón WhatsApp individual por plan
        msg_wa = (
            f"Hola YQ Corredores, soy {perfil['nombre']}. Revisé mi cotización (Folio VJ-{folio:04d}) "
            f"para viajar a {perfil['pais']} ({perfil['dias']} días) y deseo contratar {row['Aseguradora']} - {row['Plan']} "
            f"por US$ {row['Prima_Final']:,.2f}."
        )
        link_wa = f"https://wa.me/51906462225?text={urllib.parse.quote(msg_wa)}"
        
        if row["Aseguradora"] == "La Positiva":
            sub_emision = "Emisión en 2 días hábiles<br/>(requiere solicitud firmada)"
        else:
            sub_emision = "Emisión inmediata"

        accion_html = (
            f"<a href='{link_wa}' color='#089685'><font size='8.5'><b>&raquo; CONTRATAR</b></font></a><br/>"
            f"<font size='6.5' color='#666666'>{sub_emision}</font>"
        )

        tabla_res.append([celda_plan, Paragraph(precio_html, st_td_c), Paragraph(accion_html, st_td_c)])
        if es_rec:
            estilos_res.append(("BACKGROUND", (0, idx), (-1, idx), AZUL_CLARO))
            estilos_res.append(("BOX", (0, idx), (-1, idx), 1.5, AZUL_CORP))

    t_res = Table(tabla_res, colWidths=[6.4 * cm, 6.8 * cm, 5.0 * cm])
    t_res.setStyle(TableStyle(estilos_res))
    elements.append(t_res)
    elements.append(Spacer(1, 8))

    # RECOMENDACIÓN DEL EXPERTO
    elements.append(Paragraph("RECOMENDACIÓN DEL EXPERTO", st_sub))
    t_rec = Table([[Paragraph(motivo_experto, st_td)]], colWidths=[18.2 * cm])
    t_rec.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F0F4F8")),
        ("LINELEFT", (0, 0), (-1, -1), 3, AZUL_CORP),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDE_SUAVE),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(t_rec)
    elements.append(Spacer(1, 6))

    # CONSIDERACIONES IMPORTANTES (100% CONDICIONALES)
    elements.append(Paragraph("CONSIDERACIONES IMPORTANTES", st_sub))
    notas_lista = [
        "• <b>Vigencia:</b> El seguro inicia al pasar por Migraciones del Perú hacia el extranjero (no aplica en territorio nacional)."
    ]
    if tiene_pac:
        notas_lista.append("• <b>Pacífico Seguros:</b> Coberturas asumidas al 100%, sin deducibles.")
    if tiene_lp and tiene_lp_europa:
        notas_lista.append("• <b>La Positiva (Plan Europa):</b> Sin deducible. Cumple con los requisitos obligatorios del Espacio Schengen.")
    if tiene_lp and tiene_lp_clasico_vip and hay_mayor_65:
        notas_lista.append("• <b>Deducible por Edad (La Positiva Clásico/VIP):</b> Para asegurados mayores de 65 años aplica un deducible de US$ 100 en el primer evento de gastos médicos por enfermedad y/o preexistencias.")
    if tiene_lp and hay_mayor_75:
        notas_lista.append("• <b>Condiciones Mayores de 75 años (La Positiva):</b> La tarifa mostrada ya incluye el recargo del 50% (de 76 a 85 años). En este rango no aplica la cobertura de Muerte Accidental y, en planes Clásico/VIP, los gastos médicos por enfermedad/preexistencia se cubren al 50%.")
    notas_lista.append("• <b>Emisión:</b> Cotización referencial sujeta a confirmación de datos y emisión antes del inicio del viaje.")

    t_notas = Table([[Paragraph("<br/>".join(notas_lista), st_td)]], colWidths=[18.2 * cm])
    t_notas.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), GRIS_FONDO),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDE_SUAVE),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(t_notas)

    # ==========================================================================
    # PÁGINA 2: COMPARATIVO VERTICAL DETALLADO DE COBERTURAS (ESTILO HOWDEN)
    # ==========================================================================
    elements.append(PageBreak())
    elements.append(Paragraph("COMPARATIVO DETALLADO DE COBERTURAS POR PLAN", st_sub))
    elements.append(Spacer(1, 4))

    planes_list = list(df_res.iterrows())
    n_planes = len(planes_list)
    ancho_lbl = 4.6 * cm
    ancho_col = (18.2 * cm - ancho_lbl) / max(n_planes, 1)
    anchos_mat = [ancho_lbl] + [ancho_col] * n_planes

    # Fila de cabecera con logos y nombres
    fila_cab = [Paragraph("<b>COBERTURAS Y BENEFICIOS</b>", st_th)]
    detalles_por_plan = []
    for _, row in planes_list:
        detalles_por_plan.append(_obtener_detalle(row["ID"], perfil["zona_pacifico"], hay_mayor_75))
        celda_h = []
        img_sm = _obtener_logo(row["Aseguradora"], ancho_cm=min(2.1, ancho_col / cm - 0.3), alto_cm=0.65)
        if img_sm:
            t_sm = Table([[img_sm]], colWidths=[ancho_col - 0.2 * cm])
            t_sm.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("PADDING", (0, 0), (-1, -1), 1)]))
            celda_h.append(t_sm)
        else:
            celda_h.append(Paragraph(f"<b>{row['Aseguradora']}</b>", st_mat_val))
        nom_corto = row["Plan"].split("(")[0].strip()
        celda_h.append(Paragraph(f"<font color='#03318e'><b>{nom_corto}</b></font><br/><font color='#089685'><b>US$ {row['Prima_Final']:,.2f}</b></font>", st_mat_val))
        fila_cab.append(celda_h)

    matriz = [fila_cab]
    estilos_mat = [
        ("BACKGROUND", (0, 0), (0, 0), AZUL_CORP),
        ("BACKGROUND", (1, 0), (-1, 0), GRIS_FONDO),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDE_SUAVE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("PADDING", (0, 0), (-1, -1), 3.5),
    ]

    secciones_coberturas = [
        ("GASTOS MÉDICOS Y ASISTENCIA", [
            ("Gastos médicos por enfermedad", "med_enf"),
            ("Gastos médicos por accidente", "med_acc"),
            ("Enfermedades preexistentes", "preex"),
            ("Odontología de urgencia", "odonto"),
            ("Medicamentos (receta médica)", "meds"),
            ("Repatriación sanitaria", "repat_san"),
            ("Hotel por reposo / convalecencia", "hotel"),
            ("Traslado y estancia de familiar", "fam"),
            ("Deportes amateur", "deportes"),
            ("Complicaciones de embarazo", "embarazo"),
        ]),
        ("IMPREVISTOS EN EL VIAJE", [
            ("Pérdida de equipaje", "equipaje"),
            ("Demora en entrega de equipaje", "demora_eq"),
            ("Cancelación de viaje", "cancelacion"),
            ("Retraso / demora de vuelo", "retraso"),
            ("Pérdida de pasaporte", "pasaporte"),
            ("Asistencia jurídica", "juridica"),
        ]),
        ("ACCIDENTES PERSONALES", [
            ("Muerte accidental", "muerte"),
            ("Invalidez permanente por accidente", "invalidez"),
            ("Repatriación de restos mortales", "repat_fun"),
        ]),
    ]

    fila_idx = 1
    for titulo_sec, items in secciones_coberturas:
        matriz.append([Paragraph(titulo_sec, st_mat_sec)] + [""] * n_planes)
        estilos_mat.append(("SPAN", (0, fila_idx), (-1, fila_idx)))
        estilos_mat.append(("BACKGROUND", (0, fila_idx), (-1, fila_idx), colors.HexColor("#E8EFFA")))
        fila_idx += 1

        for etiqueta, clave in items:
            fila_datos = [Paragraph(etiqueta, st_mat_lbl)]
            for det in detalles_por_plan:
                fila_datos.append(Paragraph(det.get(clave, "-"), st_mat_val))
            matriz.append(fila_datos)
            if fila_idx % 2 == 0:
                estilos_mat.append(("BACKGROUND", (0, fila_idx), (-1, fila_idx), colors.HexColor("#FAFBFC")))
            fila_idx += 1

    # Fila final de botón contratar también al pie del comparativo
    fila_cta = [Paragraph("<b>CONTRATACIÓN DIRECTA</b>", st_mat_lbl)]
    for _, row in planes_list:
        msg_wa = (
            f"Hola YQ Corredores, soy {perfil['nombre']}. Revisé el detalle de coberturas (Folio VJ-{folio:04d}) "
            f"y deseo contratar {row['Aseguradora']} - {row['Plan']} por US$ {row['Prima_Final']:,.2f}."
        )
        link_wa = f"https://wa.me/51906462225?text={urllib.parse.quote(msg_wa)}"
        fila_cta.append(Paragraph(f"<a href='{link_wa}' color='#089685'><b>► CONTRATAR</b></a>", st_mat_val))
    matriz.append(fila_cta)
    estilos_mat.append(("BACKGROUND", (0, fila_idx), (-1, fila_idx), AZUL_CLARO))

    t_mat = Table(matriz, colWidths=anchos_mat, repeatRows=1)
    t_mat.setStyle(TableStyle(estilos_mat))
    elements.append(t_mat)

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
