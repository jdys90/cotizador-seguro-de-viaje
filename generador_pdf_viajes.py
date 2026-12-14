from io import BytesIO
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

def generar_pdf_viajes(perfil, df_res, id_recomendado, motivo_experto, folio):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=1.5*cm, leftMargin=1.5*cm,
        topMargin=1.5*cm, bottomMargin=1.5*cm
    )

    AZUL_CORP = colors.HexColor("#03318e")
    VERDE_TEAL = colors.HexColor("#089685")
    GRIS_FONDO = colors.HexColor("#F8F9FA")
    BORDE_SUAVE = colors.HexColor("#D0D7DE")
    DORADO_BG = colors.HexColor("#FFF8E1")

    styles = getSampleStyleSheet()
    st_titulo = ParagraphStyle('Tit', parent=styles['Heading1'], fontSize=14, textColor=AZUL_CORP, spaceAfter=4)
    st_sub = ParagraphStyle('Sub', parent=styles['Heading2'], fontSize=10, textColor=AZUL_CORP, spaceBefore=8, spaceAfter=4)
    st_norm = ParagraphStyle('Norm', parent=styles['Normal'], fontSize=8.5, leading=11, textColor=colors.HexColor("#333333"))
    st_td = ParagraphStyle('TD', parent=styles['Normal'], fontSize=7.5, leading=9.5, textColor=colors.HexColor("#222222"))
    st_th = ParagraphStyle('TH', parent=styles['Normal'], fontSize=7.5, leading=9.5, textColor=colors.white, fontName='Helvetica-Bold')

    elements = []

    # 1. ENCABEZADO
    fecha_hoy = datetime.now().strftime("%d/%m/%Y")
    header_data = [[
        Paragraph("<b>YQ CORREDORES DE SEGUROS</b><br/><font size='8' color='#555555'>Propuesta Comparativa — Seguro de Asistencia al Viajero</font>", st_titulo),
        Paragraph(f"<b>Cotización N°:</b> VJ-{folio:04d}<br/><b>Fecha:</b> {fecha_hoy}", ParagraphStyle('R', parent=st_norm, alignment=2))
    ]]
    t_head = Table(header_data, colWidths=[12.5*cm, 5.5*cm])
    t_head.setStyle(TableStyle([
        ('LINEBELOW', (0,0), (-1,-1), 1.5, AZUL_CORP),
        ('VALIGN', (0,0), (-1,-1), 'BOTTOM'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    elements.append(t_head)
    elements.append(Spacer(1, 8))

    # 2. DATOS DEL VIAJE Y ASEGURADO
    elements.append(Paragraph("1. DATOS DEL VIAJE", st_sub))
    edades_str = ", ".join([f"{e} años" for e in perfil['edades']])
    datos_viaje = [
        [Paragraph(f"<b>Cliente:</b> {perfil['nombre']}", st_td), Paragraph(f"<b>Destino:</b> {perfil['pais']} ({perfil['zona_pacifico']})", st_td)],
        [Paragraph(f"<b>Fechas:</b> Del {perfil['salida']} al {perfil['retorno']} (<b>{perfil['dias']} días</b>)", st_td), Paragraph(f"<b>Asegurados ({len(perfil['edades'])}):</b> {edades_str}", st_td)]
    ]
    t_datos = Table(datos_viaje, colWidths=[9.0*cm, 9.0*cm])
    t_datos.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), GRIS_FONDO),
        ('BOX', (0,0), (-1,-1), 0.5, BORDE_SUAVE),
        ('INNERGRID', (0,0), (-1,-1), 0.5, BORDE_SUAVE),
        ('PADDING', (0,0), (-1,-1), 5),
    ]))
    elements.append(t_datos)
    elements.append(Spacer(1, 8))

    # 3. TABLA COMPARATIVA DE PLANES
    elements.append(Paragraph("2. COMPARATIVA DE PLANES Y TARIFAS (INCLUYE IGV)", st_sub))
    tabla_data = [[
        Paragraph("Aseguradora / Plan", st_th),
        Paragraph("Asist. Médica", st_th),
        Paragraph("Preexistencias", st_th),
        Paragraph("Equipaje", st_th),
        Paragraph("Cancelación", st_th),
        Paragraph("Prima Total (US$)", st_th),
    ]]

    estilo_tabla = [
        ('BACKGROUND', (0,0), (-1,0), AZUL_CORP),
        ('BOX', (0,0), (-1,-1), 0.5, BORDE_SUAVE),
        ('INNERGRID', (0,0), (-1,-1), 0.5, BORDE_SUAVE),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('PADDING', (0,0), (-1,-1), 5),
    ]

    for idx, (_, row) in enumerate(df_res.iterrows(), start=1):
        es_rec = (row['ID'] == id_recomendado)
        etiqueta = f"★ <b>{row['Aseguradora']} - {row['Plan']}</b><br/><font size='6.5' color='#089685'>OPCIÓN RECOMENDADA</font>" if es_rec else f"<b>{row['Aseguradora']}</b> - {row['Plan']}"
        
        if row['Descuento_%'] > 0:
            precio_html = f"<strike><font size='6.5' color='#888888'>US$ {row['Prima_Base']:,.2f}</font></strike><br/><b>US$ {row['Prima_Final']:,.2f}</b> <font size='6.5' color='#089685'>(-{row['Descuento_%']}%)</font>"
        else:
            precio_html = f"<b>US$ {row['Prima_Final']:,.2f}</b>"

        tabla_data.append([
            Paragraph(etiqueta, st_td),
            Paragraph(row['Gastos_Medicos'], st_td),
            Paragraph(row['Preexistentes'], st_td),
            Paragraph(row['Equipaje'], st_td),
            Paragraph(row['Cancelacion'], st_td),
            Paragraph(precio_html, ParagraphStyle('PR', parent=st_td, alignment=2)),
        ])
        if es_rec:
            estilo_tabla.append(('BACKGROUND', (0,idx), (-1,idx), DORADO_BG))

    t_comp = Table(tabla_data, colWidths=[4.5*cm, 2.7*cm, 2.4*cm, 2.7*cm, 2.4*cm, 3.3*cm])
    t_comp.setStyle(TableStyle(estilo_tabla))
    elements.append(t_comp)
    elements.append(Spacer(1, 8))

    # 4. ANÁLISIS DEL EXPERTO
    elements.append(Paragraph("3. RECOMENDACIÓN DEL EXPERTO", st_sub))
    t_rec = Table([[Paragraph(motivo_experto, st_td)]], colWidths=[18.0*cm])
    t_rec.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F0F4F8")),
        ('LINELEFT', (0,0), (-1,-1), 3, AZUL_CORP),
        ('BOX', (0,0), (-1,-1), 0.5, BORDE_SUAVE),
        ('PADDING', (0,0), (-1,-1), 7),
    ]))
    elements.append(t_rec)
    elements.append(Spacer(1, 8))

    # 5. CONSIDERACIONES IMPORTANTES
    elements.append(Paragraph("4. CONSIDERACIONES IMPORTANTES", st_sub))
    notas = (
        "• <b>Vigencia:</b> El seguro inicia al pasar por Migraciones del Perú hacia el extranjero (no aplica en territorio nacional).<br/>"
        "• <b>Pacífico Seguros:</b> Coberturas al 100% sin deducibles. Mínimo facturable 5 días; máximo 90 días.<br/>"
        "• <b>La Positiva Seguros:</b> Plan Europa sin deducible (cumple requisito Schengen). Planes Clásico y VIP tienen deducible de US$ 100 para mayores de 65 años en el 1er evento por enfermedad. Recargo del 50% de 76 a 85 años (sin muerte accidental).<br/>"
        "• <b>Emisión:</b> Cotización referencial sujeta a confirmación de datos y emisión antes del inicio del viaje."
    )
    t_notas = Table([[Paragraph(notas, st_td)]], colWidths=[18.0*cm])
    t_notas.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), GRIS_FONDO),
        ('BOX', (0,0), (-1,-1), 0.5, BORDE_SUAVE),
        ('PADDING', (0,0), (-1,-1), 6),
    ]))
    elements.append(t_notas)

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
