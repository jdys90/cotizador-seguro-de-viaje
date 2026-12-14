from io import BytesIO
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, BooleanObject


def _up(texto):
    return str(texto or "").strip().upper()


def _split_fecha(fecha_obj):
    if not fecha_obj:
        return "", "", ""
    return f"{fecha_obj.day:02d}", f"{fecha_obj.month:02d}", f"{fecha_obj.year:04d}"


def _rellenar_pdf(ruta_plantilla, text_map, btn_map):
    reader = PdfReader(ruta_plantilla)
    writer = PdfWriter()
    writer.append(reader)

    if "/AcroForm" in writer._root_object:
        writer._root_object["/AcroForm"][NameObject("/NeedAppearances")] = BooleanObject(True)

    for page in writer.pages:
        if text_map:
            writer.update_page_form_field_values(page, text_map, auto_regenerate=True)
        annots = page.get("/Annots")
        if not annots:
            continue
        for a_ref in annots:
            a = a_ref.get_object()
            if a.get("/Subtype") != "/Widget":
                continue
            parent_ref = a.get("/Parent")
            parent = parent_ref.get_object() if parent_ref else None
            fname = str(a.get("/T") or (parent.get("/T") if parent else ""))
            if fname in btn_map:
                target = btn_map[fname]
                ap = a.get("/AP")
                on_states = []
                if ap and "/N" in ap:
                    n_obj = ap["/N"].get_object()
                    if hasattr(n_obj, "keys"):
                        on_states = [k for k in n_obj.keys() if k != "/Off"]
                if target and target in on_states:
                    a[NameObject("/AS")] = NameObject(target)
                    if parent is not None:
                        parent[NameObject("/V")] = NameObject(target)
                    else:
                        a[NameObject("/V")] = NameObject(target)
                else:
                    a[NameObject("/AS")] = NameObject("/Off")
                    if target is None and parent is not None:
                        parent[NameObject("/V")] = NameObject("/Off")

    buf = BytesIO()
    writer.write(buf)
    return buf.getvalue()


def generar_solicitud_lp_pdf(datos):
    """
    Genera el PDF autocompletado de La Positiva (Individual si hay 1 asegurado,
    Múltiples Asegurados si hay de 2 a 5 asegurados).
    """
    asegurados = datos["asegurados"]
    es_individual = (len(asegurados) == 1)
    c = datos["contratante"]
    em = datos["emergencia"]
    vj = datos["viaje"]
    hoy_d, hoy_m, hoy_y = _split_fecha(datos["fecha_hoy"])
    hoy_str = f"{hoy_d}/{hoy_m}/{hoy_y}"
    sal_d, sal_m, sal_y = _split_fecha(vj["fecha_salida"])
    ret_d, ret_m, ret_y = _split_fecha(vj["fecha_retorno"])
    c_d, c_m, c_y = _split_fecha(c.get("fecha_nac"))
    doc_contratante_txt = f"RUC {_up(c['nro_doc'])}" if c["tipo_persona"] == "Empresa (RUC)" else _up(c["nro_doc"])

    # ==========================================================================
    # MODO 1: SOLICITUD INDIVIDUAL (4 PÁGINAS)
    # ==========================================================================
    if es_individual:
        a = asegurados[0]
        a_d, a_m, a_y = _split_fecha(a.get("fecha_nac"))

        text_map = {
            # 1. Contratante
            "untitled1": _up(c["nombre"]),
            "untitled2": c_d, "untitled3": c_m, "untitled4": c_y,
            "untitled5": doc_contratante_txt,
            "untitled7": _up(c["telefono"]),
            "untitled9": _up(c["direccion"]),
            "untitled8": _up(c["distrito"]),
            "untitled10": _up(c["provincia"]),
            "untitled11": _up(c["correo"]),
            "untitled12": _up(c["ocupacion"]),
            "untitled13": _up(c["ingreso"]),
            # 2. Asegurado (Nota: 17=Día, 16=Mes, 15=Año en plantilla oficial)
            "untitled14": _up(a["nombre"]),
            "untitled17": a_d, "untitled16": a_m, "untitled15": a_y,
            "untitled19": _up(a["nro_doc"]),
            "untitled20": _up(a["direccion"]),
            "untitled21": _up(a["distrito"]),
            "untitled23": _up(a["provincia"]),
            "untitled24": _up(a["correo"]),
            "untitled22": _up(a["telefono"]),
            "untitled25": _up(a["ocupacion"]),
            "untitled26": _up(a["ingreso"]),
            "untitled28": _up(a["relacion"]),
            # 3. Emergencia
            "untitled29": _up(em["nombre"]),
            "untitled31": _up(em["fijo"]),
            "untitled30": _up(em["celular"]),
            # 4. Póliza electrónica
            "untitled32": _up(vj["correo_poliza"]),
            # 5. Viaje
            "untitled33": _up(vj["destino"]),
            "untitled34": sal_d, "untitled35": sal_m, "untitled36": sal_y,
            "untitled37": ret_d, "untitled38": ret_m, "untitled39": ret_y,
            # 7. Diagnóstico preexistencias (solo si marcó SÍ)
            "untitled40": _up(a["nombre"]) if a["preexistente"] == "SÍ" else "",
            "untitled41": _up(a["diagnostico"]) if a["preexistente"] == "SÍ" else "",
            # Fechas finales (firmas quedan en blanco)
            "untitled42": hoy_str,
            "untitled49": hoy_d, "untitled48": hoy_m, "untitled47": hoy_y,
        }

        mapa_doc_c = {"DNI": "/Yes", "CE": "/no"}
        mapa_doc_a = {"DNI": "/Yes", "CE": "/n", "PASAPORTE": "/c"}
        mapa_sexo = {"M": "/Yes", "F": "/c"}
        mapa_ec = {
            "Soltero": "/Yes", "Casado": "/d", "Viudo": "/cv",
            "Divorciado": "/wde", "Separado": "/was", "Conviviente": "/Yesi"
        }
        mapa_plan = {"Clásico": "/Yes", "Continental VIP": "/o", "Europa": "/Yesu"}
        acepta_c = datos["acepta_pub_contratante"]
        acepta_a = a["acepta_pub"]

        btn_map = {
            "1": mapa_doc_c.get(c["tipo_doc"]) if c["tipo_persona"] == "Persona Natural" else None,
            "2": mapa_doc_a.get(a["tipo_doc"]),
            "3": mapa_sexo.get(a["sexo"]),
            "4": mapa_ec.get(a["estado_civil"]),
            "5": mapa_plan.get(vj["plan"]),
            "7": "/Yesu" if a["preexistente"] == "SÍ" else "/o",
            "w": "/Yesi" if acepta_c else "/Yes",
            "q": "/Yes" if acepta_a else "/no",
            "terry": "/Yes" if acepta_c else "/o",
            "lady": "/Yes" if acepta_a else "/no}",
        }
        return _rellenar_pdf("solicitud_lp_individual.pdf", text_map, btn_map)

    # ==========================================================================
    # MODO 2: SOLICITUD MÚLTIPLES ASEGURADOS (2 A 5 PERSONAS, 6 PÁGINAS)
    # ==========================================================================
    text_map = {
        # 1. Contratante
        "untitled1": _up(c["nombre"]),
        "untitled2": c_d, "untitled3": c_m, "untitled4": c_y,
        "untitled6": doc_contratante_txt,
        "untitled5": _up(c["telefono"]),
        "untitled8": _up(c["direccion"]),
        "untitled9": _up(c["distrito"]),
        "untitled11": _up(c["provincia"]),
        "untitled10": _up(c["correo"]),
        "untitled12": _up(c["ocupacion"]),
        "untitled13": _up(c["ingreso"]),
        # 7. Emergencia
        "untitled89": _up(em["nombre"]),
        "untitled90": _up(em["fijo"]),
        "untitled91": _up(em["celular"]),
        # 9. Póliza electrónica
        "untitled143": _up(vj["correo_poliza"]),
        # 10. Viaje
        "untitled144": _up(vj["destino"]),
        "untitled145": sal_d, "untitled146": sal_m, "untitled147": sal_y,
        "untitled148": ret_d, "untitled149": ret_m, "untitled150": ret_y,
        # Fechas finales (firmas quedan en blanco)
        "untitled199": hoy_str,
        "untitled200": hoy_d, "untitled201": hoy_m, "untitled202": hoy_y,
    }

    mapa_plan_m = {"Clásico": "/Yes", "Continental VIP": "/2", "Europa": "/1"}
    acepta_c = datos["acepta_pub_contratante"]
    btn_map = {
        "untitled271": ({"DNI": "/Yes", "CE": "/1"}.get(c["tipo_doc"]) if c["tipo_persona"] == "Persona Natural" else None),
        "untitled216": mapa_plan_m.get(vj["plan"]),
        "untitled170": "/1" if acepta_c else "/2",
        "untitled181": "/Yes" if acepta_c else "/2",
    }

    # Configuración exacta por asegurado (1 al 5)
    slots = [
        {
            "tx": ("untitled14", "untitled15", "untitled16", "untitled17", "untitled18", "untitled20", "untitled21", "untitled23", "untitled24", "untitled22", "untitled25", "untitled26", "untitled28"),
            "doc": ("untitled267", {"DNI": "/Yes", "CE": "/2", "PASAPORTE": "/1"}),
            "sex": ("untitled266", {"M": "/Yes", "F": "/1"}),
            "ec":  ("untitled259", {"Soltero": "/Yes", "Casado": "/5", "Viudo": "/4", "Divorciado": "/3", "Separado": "/2", "Conviviente": "/1"}),
            "ben": ("untitled92", "untitled93", "untitled94"),
            "sal": ("untitled151", "/1", "/2"),
            "pub1": ("untitled172", "/1", "/2"),
            "pub2": ("untitled183", "/Yes", "/2"),
        },
        {
            "tx": ("untitled29", "untitled30", "untitled31", "untitled32", "untitled33", "untitled35", "untitled36", "untitled37", "untitled38", "untitled39", "untitled40", "untitled41", "untitled43"),
            "doc": ("untitled257", {"DNI": "/Yes", "CE": "/2", "PASAPORTE": "/1"}),
            "sex": ("untitled255", {"M": "/Yes", "F": "/1"}),
            "ec":  ("untitled249", {"Soltero": "/Yes", "Casado": "/5", "Viudo": "/4", "Divorciado": "/3", "Separado": "/2", "Conviviente": "/1"}),
            "ben": ("untitled101", "untitled102", "untitled103"),
            "sal": ("untitled153", "/1", "/2"),
            "pub1": ("untitled174", "/Yes", "/2"),
            "pub2": ("untitled185", "/1", "/Yes"),
        },
        {
            "tx": ("untitled44", "untitled45", "untitled46", "untitled47", "untitled48", "untitled50", "untitled51", "untitled52", "untitled53", "untitled54", "untitled55", "untitled56", "untitled58"),
            "doc": ("untitled248", {"DNI": "/Yes", "CE": "/2", "PASAPORTE": "/1"}),
            "sex": ("untitled245", {"M": "/Yes", "F": "/1"}),
            "ec":  ("untitled244", {"Soltero": "/6", "Casado": "/5", "Viudo": "/4", "Divorciado": "/3", "Separado": "/2", "Conviviente": "/1"}),
            "ben": ("untitled113", "untitled114", "untitled115"),
            "sal": ("untitled155", "/1", "/2"),
            "pub1": ("untitled176", "/1", "/Yes"),
            "pub2": ("untitled187", "/1", "/Yes"),
        },
        {
            "tx": ("untitled59", "untitled60", "untitled61", "untitled62", "untitled63", "untitled65", "untitled66", "untitled68", "untitled69", "untitled67", "untitled72", "untitled70", "untitled73"),
            "doc": ("untitled230", {"DNI": "/1", "CE": "/2", "PASAPORTE": "/4"}),
            "sex": ("untitled232", {"M": "/12", "F": "/1"}),
            "ec":  ("untitled238", {"Soltero": "/55", "Casado": "/5", "Viudo": "/4", "Divorciado": "/3", "Separado": "/2", "Conviviente": "/1"}),
            "ben": ("untitled128", "untitled122", "untitled123"),
            "sal": ("untitled157", "/1", "/2"),
            "pub1": ("untitled178", "/Yes", "/2"),
            "pub2": ("untitled189", "/1", "/Yes"),
        },
        {
            "tx": ("untitled74", "untitled75", "untitled76", "untitled77", "untitled78", "untitled80", "untitled81", "untitled83", "untitled84", "untitled82", "untitled87", "untitled85", "untitled88"),
            "doc": ("untitled219", {"DNI": "/1", "CE": "/2", "PASAPORTE": "/3"}),
            "sex": ("untitled221", {"M": "/33", "F": "/1"}),
            "ec":  ("untitled227", {"Soltero": "/6", "Casado": "/5", "Viudo": "/4", "Divorciado": "/3", "Separado": "/1", "Conviviente": "/2"}),
            "ben": ("untitled131", "untitled132", "untitled133"),
            "sal": ("untitled159", "/1", "/2"),
            "pub1": ("untitled180", "/Yes", "/2"),
            "pub2": ("untitled192", "/Yes", "/1"),
        },
    ]

    diag_slots = [
        ("untitled160", "untitled161"),
        ("untitled162", "untitled163"),
        ("untitled164", "untitled165"),
        ("untitled166", "untitled167"),
        ("untitled168", "untitled169"),
    ]
    diag_idx = 0

    for idx, a in enumerate(asegurados[:5]):
        sl = slots[idx]
        a_d, a_m, a_y = _split_fecha(a.get("fecha_nac"))
        vals = [
            _up(a["nombre"]), a_d, a_m, a_y, _up(a["nro_doc"]),
            _up(a["direccion"]), _up(a["distrito"]), _up(a["provincia"]),
            _up(a["correo"]), _up(a["telefono"]), _up(a["ocupacion"]),
            _up(a["ingreso"]), _up(a["relacion"])
        ]
        for k_tx, v_tx in zip(sl["tx"], vals):
            text_map[k_tx] = v_tx

        btn_map[sl["doc"][0]] = sl["doc"][1].get(a["tipo_doc"])
        btn_map[sl["sex"][0]] = sl["sex"][1].get(a["sexo"])
        btn_map[sl["ec"][0]] = sl["ec"][1].get(a["estado_civil"])
        btn_map[sl["sal"][0]] = sl["sal"][1] if a["preexistente"] == "SÍ" else sl["sal"][2]
        btn_map[sl["pub1"][0]] = sl["pub1"][1] if a["acepta_pub"] else sl["pub1"][2]
        btn_map[sl["pub2"][0]] = sl["pub2"][1] if a["acepta_pub"] else sl["pub2"][2]

        # Beneficiario principal (Muerte Accidental)
        if a.get("ben_nombre"):
            text_map[sl["ben"][0]] = _up(a["ben_nombre"])
            text_map[sl["ben"][1]] = _up(a.get("ben_parentesco", "HEREDERO"))
            text_map[sl["ben"][2]] = _up(a.get("ben_pct", "100%"))

        # Diagnóstico si declaró preexistencia
        if a["preexistente"] == "SÍ" and diag_idx < len(diag_slots):
            k_pac, k_diag = diag_slots[diag_idx]
            text_map[k_pac] = _up(a["nombre"])
            text_map[k_diag] = _up(a["diagnostico"])
            diag_idx += 1

    return _rellenar_pdf("solicitud_lp_multiples.pdf", text_map, btn_map)
