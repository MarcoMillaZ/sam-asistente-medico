import json
import os
from urllib.parse import quote
from nicegui import app, ui

ROBOT_TIERNO_SVG = """
<svg viewBox="0 0 36 36" width="22" height="22" fill="none" xmlns="http://www.w3.org/2000/svg">
  <line x1="18" y1="3" x2="18" y2="8" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>
  <circle cx="18" cy="3" r="2.2" fill="currentColor"/>
  <rect x="6" y="8" width="24" height="19" rx="8.5" stroke="currentColor" stroke-width="2.2" fill="currentColor" fill-opacity="0.10"/>
  <circle cx="13.5" cy="17" r="2.1" fill="currentColor"/>
  <circle cx="22.5" cy="17" r="2.1" fill="currentColor"/>
  <path d="M14.5 21.8C15.5 23.1 16.7 23.6 18 23.6C19.3 23.6 20.5 23.1 21.5 21.8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
  <rect x="12" y="28.5" width="12" height="4" rx="2" stroke="currentColor" stroke-width="2" fill="currentColor" fill-opacity="0.08"/>
</svg>
"""

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def buscar_archivo_3d() -> str | None:
  try:
    archivos = os.listdir(BASE_DIR)
  except OSError:
    return None

  prioritarios = [
      "medibot-3d.html",
      "medibot-3d.html.html",
      "medibot-3d - Copy.html",
      "medibot-3d - Copy",
      "sam-3d.html",
  ]
  for nombre in prioritarios:
    if nombre in archivos and os.path.isfile(os.path.join(BASE_DIR, nombre)):
      return nombre

  for nombre in archivos:
    ruta = os.path.join(BASE_DIR, nombre)
    if not os.path.isfile(ruta) or nombre == os.path.basename(__file__):
      continue
    bajo = nombre.lower()
    if "medibot" in bajo or "3d" in bajo or bajo.endswith(".html"):
      return nombre

  return None


ARCHIVO_3D_ENCONTRADO = buscar_archivo_3d()
app.add_static_files("/sam_files", BASE_DIR)

ANTECEDENTES_COMUNES = [
    "Diabetes",
    "Hipertensión",
    "Presión baja",
    "Asma / Respiratorio",
    "Cardiopatía",
    "Alergias",
]

OPCIONES_SEXO = [
    "Hombre",
    "Mujer",
]

OPCIONES_EMBARAZO = [
    "Sí",
    "No",
]

estado_paciente = {
    "sistema": "SAM - Sistema de Asistencia Médica",
    "nombre": "",
    "edad": None,
    "sexo": "",
    "grupo_etario": "",
    "embarazada": "",
    "peso": None,
    "estatura": None,
    "imc": None,
    "temperatura": None,
    "oxigeno": None,
    "pulso": None,
    "sintomas": "",
    "antecedentes": "",
    "hallazgos_3d": [],
    "nivel_urgencia": "EVALUACIÓN INICIAL",
    "estado_clinico": "Pendiente de evaluación",
}


def obtener_clasificacion_grupo(sexo: str, edad_val: int | None) -> tuple[str, bool]:
  sexo_limpio = sexo if sexo in OPCIONES_SEXO else "No especificado"
  es_menor = edad_val is not None and edad_val < 18
  if es_menor:
    return "Niña/Niño", True
  return sexo_limpio, False


def formatear_antecedentes(
    seleccionados: list[str], extra: str, sexo: str = "", embarazada: str = ""
) -> str:
  partes = [item.strip() for item in (seleccionados or []) if item and item.strip()]
  if sexo == "Mujer" and embarazada in ("Sí", "No"):
    partes.append(f"Embarazo: {embarazada}")
  extra_limpio = (extra or "").strip()
  if extra_limpio:
    partes.append(extra_limpio)
  return ", ".join(partes) if partes else "Ninguno reportado."


def _to_float_or_none(val) -> float | None:
  if val is None or val == "":
    return None
  try:
    return float(val)
  except (TypeError, ValueError):
    return None


def _to_int_or_none(val) -> int | None:
  if val is None or val == "":
    return None
  try:
    return int(round(float(val)))
  except (TypeError, ValueError):
    return None


def analizar_antecedentes_inteligente(
    ant_texto: str,
    sexo: str,
    embarazada: str,
    es_menor: bool,
    temp_val: float | None,
    ox_val: int | None,
    pulso_val: int | None,
    sint_lower: str,
) -> tuple[list[str], list[str], str | None, str | None]:
  consideraciones: list[str] = []
  recomendaciones: list[str] = []
  urg_override: str | None = None
  est_override: str | None = None

  if es_menor:
    consideraciones.append(
        "Clasificación etaria **Niña/Niño** (edad menor de 18 años): interpretar síntomas y signos con criterio pediátrico y supervisión adulta."
    )
    recomendaciones.append(
        "Al ser menor de 18 años (**Niña/Niño**), mantén acompañamiento de un adulto y evita automedicación."
    )

  low = (ant_texto or "").lower()
  if not low or low == "ninguno reportado.":
    return consideraciones, recomendaciones, urg_override, est_override

  if "diabet" in low:
    consideraciones.append(
        "Antecedente de **Diabetes**: vigilar glucemia, hidratación y signos de descompensación metabólica o infección."
    )
    recomendaciones.append(
        "Por tu antecedente de **diabetes**, vigila tu glucosa e hidratación y no suspendas tu plan indicado sin avisar a tu médico."
    )
    if (temp_val is not None and temp_val >= 37.8) or any(
        k in sint_lower for k in ["fiebre", "calentura", "mareo", "debilidad", "sed"]
    ):
      urg_override = "CÓDIGO AMARILLO"
      est_override = "Precaución (Antecedente metabólico)"

  if "hipertens" in low or "presión alta" in low or "presion alta" in low:
    consideraciones.append(
        "Antecedente de **Hipertensión**: vigilar presión arterial, cefalea intensa, síntomas neurológicos o torácicos y evitar descongestivos vasoconstrictores sin aval médico."
    )
    recomendaciones.append(
        "Con antecedente de **hipertensión**, evita esfuerzos bruscos, controla tu presión si tienes equipo y consulta antes de usar antigripales o descongestivos."
    )
    if (pulso_val is not None and pulso_val > 105) or any(
        k in sint_lower for k in ["cabeza", "mareo", "pecho", "visión borrosa", "vision borrosa"]
    ):
      urg_override = urg_override or "CÓDIGO AMARILLO"
      est_override = est_override or "Precaución (Control tensional)"

  if "presión baja" in low or "presion baja" in low or "hipotens" in low:
    consideraciones.append(
        "Antecedente de **Presión baja**: evaluar hidratación, cambios posturales y riesgo de mareo o lipotimia."
    )
    recomendaciones.append(
        "Por **presión baja**, levántate despacio al pasar de estar acostado o sentado a de pie y mantén buena hidratación."
    )

  if "asma" in low or "respirator" in low:
    consideraciones.append(
        "Antecedente **Respiratorio / Asma**: vigilar mecánica ventilatoria, disnea, sibilancias y saturación si está disponible."
    )
    recomendaciones.append(
        "Dado tu antecedente **respiratorio**, ten a la mano tu inhalador indicado si notas falta de aire o silbido en el pecho."
    )
    if (ox_val is not None and ox_val < 96) or any(
        k in sint_lower for k in ["aire", "respirar", "tos", "silbido", "pecho"]
    ):
      urg_override = urg_override or "CÓDIGO AMARILLO"
      est_override = est_override or "Precaución (Vía aérea)"

  if "cardiopat" in low or "corazón" in low or "corazon" in low:
    consideraciones.append(
        "Antecedente de **Cardiopatía**: priorizar evaluación médica ante dolor torácico, palpitaciones, disnea o edema."
    )
    recomendaciones.append(
        "Por tu antecedente **cardiovascular**, evita esfuerzos intensos y busca valoración médica si sientes palpitaciones, mareo o molestia en el pecho."
    )
    if any(k in sint_lower for k in ["pecho", "palpit", "aire", "mareo"]):
      urg_override = "CÓDIGO AMARILLO"
      est_override = "Precaución (Cardiovascular)"

  if "alerg" in low:
    consideraciones.append(
        "Antecedente de **Alergias**: revisar alergias medicamentosas o ambientales antes de indicar tratamientos."
    )
    recomendaciones.append(
        "Recuerda informar siempre tus **alergias** antes de tomar cualquier medicamento nuevo."
    )

  embarazo_confirmado = (sexo == "Mujer" and embarazada == "Sí") or any(
      k in low for k in ["embaraz", "gestac", "gravidez"]
  )
  if embarazo_confirmado and "embarazo: no" not in low:
    consideraciones.append(
        "Condición de **Embarazo**: priorizar seguridad materno-fetal, evitar fármacos contraindicados en gestación y vigilar signos de alarma."
    )
    recomendaciones.append(
        "En **embarazo**, evita automedicarte y consulta a tu médico ante fiebre, dolor abdominal, sangrado, cefalea intensa o cambios visuales."
    )

  if any(k in low for k in ["anticoag", "warfarina", "apixaban", "rivaroxaban", "aspirina", "antiagreg"]):
    consideraciones.append(
        "Uso de **Anticoagulantes / Antiagregantes**: vigilar sangrados, hematomas o traumatismos incluso leves."
    )
    recomendaciones.append(
        "Al usar **anticoagulantes o antiagregantes**, ten precaución con golpes o cortes y consulta si notas sangrados inusuales."
    )

  if any(k in low for k in ["renal", "riñón", "rinon", "diálisis", "dialisis", "erc"]):
    consideraciones.append(
        "Antecedente **Renal**: precaución con fármacos nefrotóxicos (como AINEs) y manejo de líquidos."
    )
    recomendaciones.append(
        "Por antecedente **renal**, evita antiinflamatorios sin indicación médica y consulta sobre tu ingesta de líquidos."
    )

  if any(k in low for k in ["hepát", "hepat", "hígado", "higado", "cirrosis"]):
    consideraciones.append(
        "Antecedente **Hepático**: precaución con fármacos de metabolismo hepático y vigilar ictericia o dolor en hipocondrio derecho."
    )

  if any(k in low for k in ["inmun", "trasplant", "quimi", "corticoid", "vih"]):
    consideraciones.append(
        "Posible **Inmunosupresión**: menor umbral para evaluación médica ante fiebre o cuadros infecciosos."
    )

  if any(k in low for k in ["tiroid", "hipotiroid", "hipertiroid"]):
    consideraciones.append(
        "Antecedente **Tiroideo**: considerar su posible relación con fatiga, cambios térmicos o frecuencia cardíaca."
    )

  if not consideraciones:
    consideraciones.append(
        f"Antecedente registrado (**{ant_texto}**): integrar al contexto clínico y evitar automedicación sin supervisión."
    )

  return consideraciones, recomendaciones, urg_override, est_override


def calcular_prediagnostico(
    nombre,
    edad,
    sexo,
    embarazada,
    peso,
    estatura,
    temperatura,
    oxigeno,
    pulso,
    sintomas,
    antecedentes_str="Ninguno reportado.",
    hallazgos_3d: list[str] | None = None,
):
  nombre_limpio = (nombre or "").strip() or "No especificado"
  edad_val = _to_int_or_none(edad)
  peso_val = _to_float_or_none(peso)
  estatura_val = _to_float_or_none(estatura)
  temp_val = _to_float_or_none(temperatura)
  ox_val = _to_int_or_none(oxigeno)
  pulso_val = _to_int_or_none(pulso)

  sexo_limpio = sexo if sexo in OPCIONES_SEXO else "No especificado"
  grupo_etario, es_menor = obtener_clasificacion_grupo(sexo_limpio, edad_val)
  embarazada_limpia = embarazada if sexo_limpio == "Mujer" and embarazada in OPCIONES_EMBARAZO else ""

  imc_val = None
  if peso_val is not None and estatura_val is not None and estatura_val > 0:
    imc_val = round(peso_val / ((estatura_val / 100.0) ** 2), 2)

  ant_limpios = (antecedentes_str or "").strip() or "Ninguno reportado."
  sintomas_limpios = (sintomas or "").strip()
  hallazgos_lista = [h.strip() for h in (hallazgos_3d or []) if h and h.strip()]

  texto_clinico_completo = " ".join([sintomas_limpios, *hallazgos_lista]).strip()
  sint_lower = texto_clinico_completo.lower()

  datos_omitidos = []
  if temp_val is None:
    datos_omitidos.append("temperatura")
  if ox_val is None:
    datos_omitidos.append("saturación de oxígeno (SpO2)")
  if pulso_val is None:
    datos_omitidos.append("frecuencia cardíaca")
  if peso_val is None or estatura_val is None:
    datos_omitidos.append("peso/estatura")

  sin_constantes_vitales = (temp_val is None) and (ox_val is None) and (pulso_val is None)

  pulso_alto_umbral = 135 if (es_menor or (edad_val is not None and edad_val < 12)) else 120
  if (
      (temp_val is not None and temp_val >= 38.5)
      or (ox_val is not None and ox_val < 92)
      or (pulso_val is not None and (pulso_val > pulso_alto_umbral or pulso_val < 50))
      or any(k in sint_lower for k in ["falta de aire", "no puedo respirar", "dolor en el pecho", "opresión en el pecho", "desmayo"])
  ):
    urgencia = "CÓDIGO ROJO"
    estado = "Urgente"
    badge_color = "text-rose-700 bg-rose-50 border-rose-200"
  elif (
      (temp_val is not None and 37.5 <= temp_val < 38.5)
      or (ox_val is not None and 92 <= ox_val < 95)
      or (pulso_val is not None and 100 < pulso_val <= pulso_alto_umbral)
      or any(k in sint_lower for k in ["fiebre", "calentura", "visión borrosa", "vision borrosa", "mareo"])
  ):
    urgencia = "CÓDIGO AMARILLO"
    estado = "Precaución"
    badge_color = "text-amber-700 bg-amber-50 border-amber-200"
  elif sin_constantes_vitales:
    urgencia = "PREDIAGNÓSTICO GENERAL"
    estado = "Basado en síntomas (sin constantes)"
    badge_color = "text-sky-800 bg-sky-50 border-sky-200"
  else:
    urgencia = "CÓDIGO VERDE"
    estado = "Estable"
    badge_color = "text-emerald-700 bg-emerald-50 border-emerald-200"

  consideraciones, recomendaciones_ant, urg_ov, est_ov = analizar_antecedentes_inteligente(
      ant_limpios, sexo_limpio, embarazada_limpia, es_menor, temp_val, ox_val, pulso_val, sint_lower
  )
  if urg_ov and urgencia not in ("CÓDIGO ROJO",):
    urgencia = urg_ov
    estado = est_ov or estado
    badge_color = "text-amber-700 bg-amber-50 border-amber-200"

  orientaciones_sindromicas = []
  if any(k in sint_lower for k in ["gripa", "gripe", "congestión", "congestion", "mocos", "estornud", "tos", "garganta", "tragar"]):
    orientaciones_sindromicas.append("Cuadro respiratorio alto / viral leve a moderado (evaluación clínica general).")
  if any(k in sint_lower for k in ["fiebre", "calentura", "escalofr", "cuerpo cortado", "cansancio", "debilidad", "fatiga"]):
    orientaciones_sindromicas.append("Malestar general o síndrome febril inespecífico.")
  if any(k in sint_lower for k in ["cabeza", "cefalea", "mareo", "visión borrosa", "vision borrosa"]):
    orientaciones_sindromicas.append("Cefalea o síntomas neurológicos/vestibulares a precisar en consulta.")
  if any(k in sint_lower for k in ["estómago", "estomago", "náusea", "nausea", "vómito", "vomito", "diarrea", "abdomen", "cólico", "colico"]):
    orientaciones_sindromicas.append("Molestia gastrointestinal inespecífica.")
  if not orientaciones_sindromicas:
    orientaciones_sindromicas.append(
        "Orientación general limitada: se apoya principalmente en el relato del paciente sin mediciones objetivas."
        if sin_constantes_vitales
        else "Evaluación inicial según los datos registrados."
    )

  estado_paciente.update({
      "nombre": nombre if nombre is not None else "",
      "edad": edad_val,
      "sexo": sexo_limpio,
      "grupo_etario": grupo_etario,
      "embarazada": embarazada_limpia,
      "peso": peso_val,
      "estatura": int(estatura_val) if estatura_val is not None else None,
      "imc": imc_val,
      "temperatura": temp_val,
      "oxigeno": ox_val,
      "pulso": pulso_val,
      "sintomas": sintomas_limpios,
      "antecedentes": ant_limpios,
      "hallazgos_3d": hallazgos_lista,
      "nivel_urgencia": urgencia,
      "estado_clinico": estado,
  })

  edad_str = f"{edad_val} años" if edad_val is not None else "No especificada"
  if peso_val is not None and estatura_val is not None and imc_val is not None:
    antro_str = f"{peso_val} kg | {int(estatura_val)} cm | IMC {imc_val:.2f} kg/m²"
  elif peso_val is not None:
    antro_str = f"{peso_val} kg (estatura no registrada)"
  elif estatura_val is not None:
    antro_str = f"{int(estatura_val)} cm (peso no registrado)"
  else:
    antro_str = "No registrada (opcional)"

  temp_str = f"{temp_val} °C" if temp_val is not None else "No medida"
  ox_str = f"{ox_val}%" if ox_val is not None else "No medida"
  pulso_str = f"{pulso_val} lpm" if pulso_val is not None else "No medido"

  linea_sexo_grupo = (
      f"**Grupo:** **{grupo_etario}** (Sexo: {sexo_limpio})"
      if es_menor and sexo_limpio != "No especificado"
      else f"**Sexo/Grupo:** **{grupo_etario}**"
  )

  linea_embarazo = ""
  if sexo_limpio == "Mujer" and embarazada_limpia:
    linea_embarazo = f"\n- **Embarazo:** {embarazada_limpia}"

  bloque_limitacion = ""
  if datos_omitidos:
    bloque_limitacion = (
        "\n- **Alcance / Datos no medidos:** Prediagnóstico general debido a la falta de "
        f"{', '.join(datos_omitidos)}; se prioriza el relato sintomático del paciente."
    )

  bloque_orientacion = "\n- **Orientación sindrómica general:**\n" + "\n".join(
      f"  - {item}" for item in orientaciones_sindromicas
  )

  bloque_3d = ""
  if hallazgos_lista:
    bloque_3d = "\n- **Hallazgos recopilados en entrevista SAM 3D:**\n" + "\n".join(
        f"  - {item}" for item in hallazgos_lista
    )

  bloque_alertas = ""
  if consideraciones:
    bloque_alertas = "\n- **Consideraciones clínicas por antecedentes:**\n" + "\n".join(
        f"  - {item}" for item in consideraciones
    )

  reporte_medico = (
      f"### Prediagnóstico Clínico · SAM\n"
      f"- **Paciente:** {nombre_limpio} | {linea_sexo_grupo} | **Edad:** {edad_str}{linea_embarazo}\n"
      f"- **Antecedentes / Condiciones:** **{ant_limpios}**\n"
      f"- **Antropometría:** {antro_str}\n"
      f"- **Clasificación:** **{urgencia}** ({estado})\n"
      f"- **Constantes vitales:** Temp {temp_str} | SpO2 {ox_str} | Pulso {pulso_str}\n"
      f"- **Síntomas reportados:** {sintomas_limpios or 'No especificados'}"
      f"{bloque_orientacion}"
      f"{bloque_3d}"
      f"{bloque_alertas}"
      f"{bloque_limitacion}\n\n"
      "*Prediagnóstico generado por SAM — Sistema de Asistencia Médica para revisión médica profesional.*"
  )

  if recomendaciones_ant:
    cuerpo_pac = " ".join(recomendaciones_ant)
  else:
    cuerpo_pac = "Mantén una hidratación adecuada, descansa y observa cómo evolucionan tus síntomas."

  if sin_constantes_vitales:
    cuerpo_pac += (
        " Como no se registraron signos vitales (temperatura, saturación o pulso), esta orientación es general "
        "y se basa principalmente en lo que reportaste."
    )

  cierre_paciente = (
      "Acude a valoración médica si aparece dificultad para respirar, dolor en el pecho, fiebre persistente o mareos intensos."
      if urgencia in ("CÓDIGO ROJO", "CÓDIGO AMARILLO")
      else "Si tienes otra pregunta o sientes algo más, aquí me puedes consultar o acudir a revisión médica."
  )

  reporte_paciente = (
      f"### Reporte para el Paciente · {nombre_limpio}\n"
      f"**SAM** ha revisado tu información (**{grupo_etario}**, {edad_str}) y tus antecedentes (**{ant_limpios}**):\n\n"
      f"- **Temperatura:** {temp_str}\n"
      f"- **Oxigenación:** {ox_str}\n"
      f"- **Frecuencia cardíaca:** {pulso_str}\n"
      f"- **Estado general:** {estado}\n\n"
      f"{cuerpo_pac} {cierre_paciente}"
  )
  return reporte_medico, reporte_paciente, urgencia, badge_color


def sincronizar_iframe_3d():
  if not ARCHIVO_3D_ENCONTRADO:
    return
  payload_json = json.dumps(estado_paciente, ensure_ascii=False)
  payload_url = quote(payload_json)
  ruta_iframe = f"/sam_files/{quote(ARCHIVO_3D_ENCONTRADO)}?data={payload_url}"
  js_code = f"""
    (() => {{
      const iframe = document.getElementById('sam-3d-frame');
      if (!iframe) return;
      const payload = {payload_json};
      try {{
        iframe.contentWindow?.postMessage({{ type: 'SAM_SYNC_DIAGNOSTICO', data: payload }}, '*');
      }} catch (e) {{}}
      const desiredSrc = {json.dumps(ruta_iframe)};
      if (iframe.getAttribute('src') !== desiredSrc) {{
        iframe.setAttribute('src', desiredSrc);
      }}
    }})();
    """
  ui.run_javascript(js_code)


@ui.page("/")
def main_page():
  ui.dark_mode(False)
  ui.query("body").style(
      "background-color: #f4f7fb; color: #172554; font-family: Inter, system-ui,"
      " sans-serif;"
  )

  with ui.header().classes(
      "!bg-[#172554] text-white border-b border-blue-900 px-6 py-3.5 items-center"
      " justify-between shadow-sm"
  ):
    with ui.row().classes("items-center gap-3.5"):
      with ui.element("div").classes(
          "w-10 h-10 rounded-xl bg-[#1e3a8a] border border-sky-300/40 flex"
          " items-center justify-center"
      ):
        ui.icon("health_and_safety", size="24px").classes("text-sky-300")
      with ui.column().classes("gap-0"):
        with ui.row().classes("items-center gap-2.5"):
          ui.label("SAM").classes(
              "text-xl font-black tracking-wider text-white leading-none"
          )
          ui.label("SISTEMA DE ASISTENCIA MÉDICA").classes(
              "text-[11px] font-semibold tracking-widest uppercase text-sky-200"
              " bg-[#1e3a8a] border border-sky-400/30 px-2.5 py-0.5"
              " rounded-full"
          )
        ui.label(
            "Plataforma de Prediagnóstico Clínico y Asistente Virtual 3D"
        ).classes("text-xs text-blue-100 mt-0.5")

    with ui.row().classes("items-center gap-2 hidden sm:flex"):
      ui.icon("verified_user", size="18px").classes("text-sky-300")
      ui.label("Interfaz Clínica").classes("text-xs font-medium text-blue-100")

  with ui.tabs(value="Prediagnóstico IA").classes(
      "w-full bg-white text-[#1e3a8a] border-b border-slate-200 px-6"
  ) as tabs:
    ui.tab("Prediagnóstico IA", icon="medical_services").classes(
        "font-semibold text-[#1e3a8a]"
    )
    with ui.tab("Asistente 3D", label="").classes(
        "font-semibold text-[#1e3a8a]"
    ):
      with ui.row().classes("items-center gap-2"):
        ui.html(ROBOT_TIERNO_SVG, sanitize=False).classes(
            "text-[#1d4ed8] flex items-center"
        )
        ui.label("Asistente 3D").classes("font-semibold text-[#1e3a8a]")

  seccion_diag = ui.column().classes("w-full max-w-7xl mx-auto px-4 sm:px-6 py-6")
  with seccion_diag:
    with ui.row().classes("w-full gap-6 items-start"):
      with ui.card().classes(
          "w-full md:w-[430px] bg-white border border-slate-200/90"
          " rounded-2xl p-6 gap-3.5 shadow-sm"
      ):
        with ui.row().classes("items-center justify-between w-full"):
          with ui.row().classes("items-center gap-2"):
            ui.icon("edit_note", size="22px").classes("text-[#1e3a8a]")
            ui.label("Registro Clínico").classes(
                "text-base font-bold text-[#172554]"
            )
          ui.label("SAM").classes(
              "text-[11px] font-bold text-[#1e3a8a] bg-blue-50 border"
              " border-blue-200 px-2.5 py-0.5 rounded-md"
          )

        nombre_in = (
            ui.input(
                "Nombre del paciente *",
                value="",
                placeholder="Escribe tu nombre...",
            )
            .props("outlined dense color=indigo-10")
            .classes("w-full")
        )

        with ui.row().classes("w-full gap-2.5 items-center"):
          edad_in = (
              ui.number(
                  "Edad *",
                  value=None,
                  placeholder="Ej. 16",
                  min=0,
                  max=120,
              )
              .props("outlined dense clearable color=indigo-10")
              .classes("w-28")
          )
          sexo_in = (
              ui.select(
                  OPCIONES_SEXO,
                  label="Sexo *",
                  value=None,
              )
              .props("outlined dense clearable color=indigo-10")
              .classes("flex-1")
          )

        embarazo_in = (
            ui.select(
                OPCIONES_EMBARAZO,
                label="¿Está embarazada? *",
                value=None,
            )
            .props("outlined dense clearable color=indigo-10")
            .classes("w-full")
        )
        embarazo_in.set_visibility(False)

        def on_sexo_change(e):
          es_mujer = e.value == "Mujer"
          embarazo_in.set_visibility(es_mujer)
          if not es_mujer:
            embarazo_in.value = None

        sexo_in.on_value_change(on_sexo_change)

        with ui.row().classes("w-full gap-2.5"):
          peso_in = (
              ui.number(
                  "Peso kg (opcional)",
                  value=None,
                  placeholder="Opcional",
                  min=2,
                  max=250,
                  step=0.5,
              )
              .props("outlined dense clearable color=indigo-10")
              .classes("flex-1")
          )
          estatura_in = (
              ui.number(
                  "Estatura cm (opcional)",
                  value=None,
                  placeholder="Opcional",
                  min=40,
                  max=230,
              )
              .props("outlined dense clearable color=indigo-10")
              .classes("flex-1")
          )

        ui.separator().classes("bg-slate-200 my-1")
        with ui.row().classes("items-center gap-1.5"):
          ui.icon("history_edu", size="19px").classes("text-[#1e3a8a]")
          ui.label("Antecedentes y Enfermedades").classes(
              "text-sm font-bold text-[#172554]"
          )

        antecedentes_checks = {}
        with ui.column().classes(
            "w-full gap-1 bg-slate-50/90 border border-slate-200/80 rounded-xl p-3"
        ):
          ui.label("Selecciona condiciones médicas previas (opcional):").classes(
              "text-xs font-semibold text-[#1e3a8a] mb-1"
          )
          with ui.row().classes("w-full gap-x-4 gap-y-1 flex-wrap"):
            for cond in ANTECEDENTES_COMUNES:
              antecedentes_checks[cond] = (
                  ui.checkbox(cond, value=False)
                  .props("dense color=indigo-10")
                  .classes("text-xs text-slate-700")
              )

        antecedentes_extra_in = (
            ui.input(
                "Otros antecedentes, enfermedades o medicamentos",
                value="",
                placeholder="Ej. Anticoagulantes, renal, alergias...",
            )
            .props("outlined dense clearable color=indigo-10")
            .classes("w-full")
        )

        ui.separator().classes("bg-slate-200 my-1")
        with ui.row().classes("items-center gap-1.5"):
          ui.icon("monitor_heart", size="19px").classes("text-[#1e3a8a]")
          ui.label("Constantes Vitales (Opcionales)").classes(
              "text-sm font-bold text-[#172554]"
          )

        temp_in = (
            ui.number(
                "Temperatura °C (opcional)",
                value=None,
                placeholder="Déjalo vacío si no mediste",
                min=34,
                max=43,
                step=0.1,
            )
            .props("outlined dense clearable color=indigo-10")
            .classes("w-full")
        )

        with ui.column().classes("w-full gap-1.5 pt-1"):
          with ui.row().classes("items-center justify-between w-full"):
            ui.label("Saturación de oxígeno SpO2 % (opcional)").classes(
                "text-xs font-semibold text-[#1e3a8a]"
            )
            spo2_no_medido = (
                ui.checkbox("No medido", value=True)
                .props("dense color=indigo-10")
                .classes("text-xs text-slate-600")
            )
          oxigeno_in = ui.slider(min=50, max=100, value=98).props(
              "label-always color=indigo-10"
          )
          oxigeno_in.set_visibility(False)
          oxigeno_in.disable()

          def on_spo2_toggle(e):
            no_medido = bool(e.value)
            oxigeno_in.set_visibility(not no_medido)
            if no_medido:
              oxigeno_in.disable()
            else:
              oxigeno_in.enable()

          spo2_no_medido.on_value_change(on_spo2_toggle)

        pulso_in = (
            ui.number(
                "Frecuencia cardíaca lpm (opcional)",
                value=None,
                placeholder="Déjalo vacío si no mediste",
                min=30,
                max=220,
            )
            .props("outlined dense clearable color=indigo-10")
            .classes("w-full")
        )

        sintomas_in = (
            ui.textarea(
                "Síntomas reportados *",
                value="",
                placeholder="Describe cómo te sientes o qué síntomas presentas...",
            )
            .props("outlined rows=3 color=indigo-10")
            .classes("w-full")
        )

        btn_run = ui.button("EJECUTAR PREDIAGNÓSTICO", icon="favorite").classes(
            "w-full !bg-[#1e3a8a] hover:!bg-[#1d4ed8] !text-white font-semibold"
            " py-2.5 rounded-xl shadow-sm transition"
        )

      with ui.card().classes(
          "flex-1 min-w-[300px] bg-white border border-slate-200/90"
          " rounded-2xl p-6 gap-4 shadow-sm"
      ):
        with ui.row().classes(
            "w-full items-center justify-between gap-2 flex-wrap"
        ):
          with ui.row().classes("items-center gap-2"):
            ui.icon("analytics", size="22px").classes("text-[#1e3a8a]")
            ui.label("Evaluación y Reportes SAM").classes(
                "text-base font-bold text-[#172554]"
            )
          urgencia_badge = ui.label(
              f"{estado_paciente['nivel_urgencia']} ·"
              f" {estado_paciente['estado_clinico']}"
          ).classes(
              "text-xs font-bold px-3 py-1 rounded-full border text-sky-800"
              " bg-sky-50 border-sky-200"
          )

        with ui.tabs().classes(
            "w-full text-[#1e3a8a] border-b border-slate-200"
        ) as report_tabs:
          tab_med = ui.tab("Prediagnóstico", icon="assignment").classes(
              "font-semibold text-[#1e3a8a]"
          )
          tab_pac = ui.tab("REPORTE PARA EL PACIENTE", icon="favorite").classes(
              "font-semibold text-[#1e3a8a]"
          )

        with ui.tab_panels(report_tabs, value=tab_med).classes(
            "w-full bg-slate-50/90 border border-slate-200/80 rounded-xl p-4"
        ):
          with ui.tab_panel(tab_med):
            med_out = ui.markdown(
                "Completa los campos obligatorios (**nombre, edad, sexo y síntomas reportados**); las constantes vitales son opcionales."
            ).classes("text-[#1e3a8a] text-sm leading-relaxed")
          with ui.tab_panel(tab_pac):
            pac_out = ui.markdown(
                "Aquí aparecerá el reporte para el paciente."
            ).classes("text-[#1e3a8a] text-sm leading-relaxed")

  seccion_3d = ui.column().classes("w-full max-w-7xl mx-auto px-4 sm:px-6 py-6")
  seccion_3d.set_visibility(False)

  with seccion_3d:
    with ui.row().classes("w-full items-center justify-between mb-3 gap-2"):
      with ui.row().classes("items-center gap-2"):
        ui.html(ROBOT_TIERNO_SVG, sanitize=False).classes(
            "text-[#1d4ed8] flex items-center"
        )
        ui.label("Asistente Virtual 3D · SAM").classes(
            "text-lg font-bold text-[#172554]"
        )

    with ui.card().classes(
        "w-full bg-white border-2 border-[#1e3a8a]/20 rounded-2xl p-3 shadow-sm"
    ):
      if ARCHIVO_3D_ENCONTRADO:
        payload_url = quote(json.dumps(estado_paciente, ensure_ascii=False))
        ruta_iframe = (
            f"/sam_files/{quote(ARCHIVO_3D_ENCONTRADO)}?data={payload_url}"
        )
        ui.html(
            f'<iframe id="sam-3d-frame" src="{ruta_iframe}" '
            'style="width:100%; height:720px; border:1px solid #cbd5e1;'
            ' border-radius:12px; display:block; background:#ffffff;" '
            'allow="microphone; camera; autoplay"></iframe>',
            sanitize=False,
        ).classes("w-full")
      else:
        ui.label(
            "No se encontró el archivo del Asistente Virtual 3D en la carpeta del"
            " proyecto."
        ).classes("text-amber-700 font-semibold text-sm p-4")

  def _validar_obligatorios() -> list[str]:
    faltantes = []
    if not (nombre_in.value or "").strip():
      faltantes.append("Nombre del paciente")
    if edad_in.value is None or edad_in.value == "":
      faltantes.append("Edad")
    if sexo_in.value not in OPCIONES_SEXO:
      faltantes.append("Sexo")
    if sexo_in.value == "Mujer" and embarazo_in.value not in OPCIONES_EMBARAZO:
      faltantes.append("¿Está embarazada?")
    if not (sintomas_in.value or "").strip():
      faltantes.append("Síntomas reportados")
    return faltantes

  def _ejecutar_calculo_y_refrescar():
    sexo_actual = sexo_in.value or ""
    embarazo_actual = embarazo_in.value if sexo_actual == "Mujer" else ""
    seleccionados = [
        cond for cond, chk in antecedentes_checks.items() if chk.value
    ]
    ant_resumen = formatear_antecedentes(
        seleccionados,
        antecedentes_extra_in.value,
        sexo=sexo_actual,
        embarazada=embarazo_actual,
    )
    ox_valor = None if spo2_no_medido.value else oxigeno_in.value

    rm, rp, urg, badge_cls = calcular_prediagnostico(
        nombre_in.value,
        edad_in.value,
        sexo_actual,
        embarazo_actual,
        peso_in.value,
        estatura_in.value,
        temp_in.value,
        ox_valor,
        pulso_in.value,
        sintomas_in.value,
        ant_resumen,
        estado_paciente.get("hallazgos_3d", []),
    )
    med_out.set_content(rm)
    pac_out.set_content(rp)
    urgencia_badge.set_text(f"{urg} · {estado_paciente['estado_clinico']}")
    urgencia_badge.classes(
        replace=f"text-xs font-bold px-3 py-1 rounded-full border {badge_cls}"
    )
    return urg

  def on_run():
    faltantes = _validar_obligatorios()
    if faltantes:
      ui.notify(
          f"Completa los campos obligatorios: {', '.join(faltantes)}.",
          type="warning",
      )
      return

    _ejecutar_calculo_y_refrescar()
    sincronizar_iframe_3d()
    nombre_toast = (nombre_in.value or "").strip()
    ui.notify(
        f"SAM actualizó el prediagnóstico de {nombre_toast}",
        type="positive",
    )

  def recibir_hallazgo_3d(event):
    args = event.args or {}
    hallazgo = (args.get("hallazgo_clinico") or "").strip()
    if not hallazgo:
      return
    low = hallazgo.lower()
    if low in ("ok", "bye", "ok, sam bye", "gracias", "hola", "adiós", "adios"):
      return
    lista = estado_paciente.setdefault("hallazgos_3d", [])
    if hallazgo not in lista:
      lista.append(hallazgo)
    if not _validar_obligatorios():
      _ejecutar_calculo_y_refrescar()
    ui.notify("SAM 3D agregó un hallazgo clínico al prediagnóstico.", type="info")

  ui.on("sam_hallazgo_3d", recibir_hallazgo_3d)

  def registrar_listener_js():
    ui.run_javascript(
        """
        if (!window.__samHallazgoListenerAttached) {
          window.__samHallazgoListenerAttached = true;
          window.addEventListener('message', (event) => {
            if (event.data && event.data.type === 'SAM_ENTREVISTA_HALLAZGO') {
              if (typeof emitEvent === 'function') {
                emitEvent('sam_hallazgo_3d', { hallazgo_clinico: event.data.hallazgo_clinico || '' });
              }
            }
          });
        }
        """
    )

  ui.timer(0.3, registrar_listener_js, once=True)

  def cambiar_pestana(e):
    es_3d = e.value == "Asistente 3D"
    seccion_diag.set_visibility(not es_3d)
    seccion_3d.set_visibility(es_3d)
    if es_3d:
      sincronizar_iframe_3d()

  tabs.on_value_change(cambiar_pestana)
  btn_run.on("click", on_run)


ui.run(
    title="SAM | Sistema de Asistencia Médica",
    port=int(os.environ.get("PORT", 8080)),
)
