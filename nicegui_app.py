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

estado_paciente = {
    "sistema": "SAM - Sistema de Asistencia Médica",
    "nombre": "Paciente",
    "edad": 16,
    "peso": 60.0,
    "estatura": 170,
    "imc": round(60.0 / ((170 / 100) ** 2), 2),
    "temperatura": 37.0,
    "oxigeno": 98,
    "pulso": 75,
    "sintomas": "Sin síntomas graves reportados.",
    "nivel_urgencia": "CÓDIGO VERDE",
    "estado_clinico": "Estable",
}


def calcular_prediagnostico(
    nombre, edad, peso, estatura, temperatura, oxigeno, pulso, sintomas
):
  peso_val = float(peso or 60.0)
  estatura_val = float(estatura or 170.0)
  temp_val = float(temperatura or 37.0)
  ox_val = int(oxigeno or 98)
  pulso_val = int(pulso or 75)
  edad_val = int(edad or 16)
  imc = peso_val / ((estatura_val / 100.0) ** 2)

  if temp_val >= 38.5 or ox_val < 92 or pulso_val > 120 or pulso_val < 50:
    urgencia = "CÓDIGO ROJO"
    estado = "Urgente"
    badge_color = "text-rose-700 bg-rose-50 border-rose-200"
  elif (
      (37.5 <= temp_val < 38.5)
      or (92 <= ox_val < 95)
      or (100 < pulso_val <= 120)
  ):
    urgencia = "CÓDIGO AMARILLO"
    estado = "Precaución"
    badge_color = "text-amber-700 bg-amber-50 border-amber-200"
  else:
    urgencia = "CÓDIGO VERDE"
    estado = "Estable"
    badge_color = "text-emerald-700 bg-emerald-50 border-emerald-200"

  nombre_limpio = (nombre or "Paciente").strip()
  sintomas_limpios = (
      sintomas or "Sin síntomas graves reportados."
  ).strip()

  estado_paciente.update({
      "nombre": nombre_limpio,
      "edad": edad_val,
      "peso": peso_val,
      "estatura": int(estatura_val),
      "imc": round(float(imc), 2),
      "temperatura": temp_val,
      "oxigeno": ox_val,
      "pulso": pulso_val,
      "sintomas": sintomas_limpios,
      "nivel_urgencia": urgencia,
      "estado_clinico": estado,
  })

  reporte_medico = (
      f"### Prediagnóstico · SAM\n"
      f"- **Paciente:** {nombre_limpio} | **Edad:** {edad_val} años\n"
      f"- **Antropometría:** {peso_val} kg | {int(estatura_val)} cm | IMC"
      f" {imc:.2f} kg/m²\n"
      f"- **Clasificación:** **{urgencia}** ({estado})\n"
      f"- **Signos vitales:** {temp_val} °C | SpO2 {ox_val}% | Pulso"
      f" {pulso_val} lpm\n"
      f"- **Síntomas reportados:** {sintomas_limpios}\n\n"
      "*Prediagnóstico generado por SAM — Sistema de Asistencia Médica."
      " Enviado a un médico profesional.*"
  )

  reporte_paciente = (
      f"### Reporte para el Paciente · {nombre_limpio}\n"
      f"**SAM** ha analizado tus datos y constantes vitales para darte una"
      " orientación clara:\n\n"
      f"- **Temperatura:** {temp_val} °C\n"
      f"- **Oxigenación:** {ox_val}%\n"
      f"- **Frecuencia cardíaca:** {pulso_val} lpm\n"
      f"- **Estado general:** {estado}\n\n"
      "Descansa en un lugar fresco, mantén una buena hidratación y busca"
      " atención médica si presentas fiebre persistente, mareos intensos o"
      " dificultad para respirar."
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
  tab_diag = ui.tab("Prediagnóstico IA", icon="medical_services").classes(
      "font-semibold text-[#1e3a8a]"
  )
  with ui.tab("Asistente 3D", label="").classes(
      "font-semibold text-[#1e3a8a]"
  ) as tab_robot:
    with ui.row().classes("items-center gap-2"):
      ui.html(ROBOT_TIERNO_SVG, sanitize=False).classes(
          "text-[#1d4ed8] flex items-center"
      )
      ui.label("Asistente 3D").classes("font-semibold text-[#1e3a8a]")

seccion_diag = ui.column().classes("w-full max-w-7xl mx-auto px-4 sm:px-6 py-6")
with seccion_diag:
  with ui.row().classes("w-full gap-6 items-start"):
    with ui.card().classes(
        "w-full md:w-[420px] bg-white border border-slate-200/90"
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
          ui.input("Nombre del paciente", value=estado_paciente["nombre"])
          .props("outlined dense color=indigo-10")
          .classes("w-full")
      )
      with ui.row().classes("w-full gap-2.5"):
        edad_in = (
            ui.number("Edad", value=estado_paciente["edad"], min=1, max=120)
            .props("outlined dense color=indigo-10")
            .classes("flex-1")
        )
        peso_in = (
            ui.number(
                "Peso (kg)",
                value=estado_paciente["peso"],
                min=2,
                max=200,
                step=0.5,
            )
            .props("outlined dense color=indigo-10")
            .classes("flex-1")
        )
        estatura_in = (
            ui.number(
                "Estatura (cm)",
                value=estado_paciente["estatura"],
                min=40,
                max=230,
            )
            .props("outlined dense color=indigo-10")
            .classes("flex-1")
        )

      ui.separator().classes("bg-slate-200 my-1")
      with ui.row().classes("items-center gap-1.5"):
        ui.icon("monitor_heart", size="19px").classes("text-[#1e3a8a]")
        ui.label("Constantes Vitales").classes(
            "text-sm font-bold text-[#172554]"
        )

      temp_in = (
          ui.number(
              "Temperatura (°C)",
              value=estado_paciente["temperatura"],
              min=34,
              max=43,
              step=0.1,
          )
          .props("outlined dense color=indigo-10")
          .classes("w-full")
      )

      with ui.column().classes("w-full gap-1 pt-1"):
        ui.label("Saturación de oxígeno (SpO2 %)").classes(
            "text-xs font-semibold text-[#1e3a8a]"
        )
        oxigeno_in = ui.slider(
            min=50, max=100, value=estado_paciente["oxigeno"]
        ).props("label-always color=indigo-10")

      pulso_in = (
          ui.number(
              "Frecuencia cardíaca (lpm)",
              value=estado_paciente["pulso"],
              min=30,
              max=220,
          )
          .props("outlined dense color=indigo-10")
          .classes("w-full")
      )
      sintomas_in = (
          ui.textarea(
              "Síntomas reportados", value=estado_paciente["sintomas"]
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
            "text-xs font-bold px-3 py-1 rounded-full border text-emerald-700"
            " bg-emerald-50 border-emerald-200"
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
              "Completa los datos clínicos y presiona **EJECUTAR"
              " PREDIAGNÓSTICO** para generar el reporte de **SAM**."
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


def cambiar_pestana(e):
  es_3d = e.value == "Asistente 3D"
  seccion_diag.set_visibility(not es_3d)
  seccion_3d.set_visibility(es_3d)
  if es_3d:
    sincronizar_iframe_3d()


tabs.on_value_change(cambiar_pestana)


def on_run():
  rm, rp, urg, badge_cls = calcular_prediagnostico(
      nombre_in.value,
      edad_in.value,
      peso_in.value,
      estatura_in.value,
      temp_in.value,
      oxigeno_in.value,
      pulso_in.value,
      sintomas_in.value,
  )
  med_out.set_content(rm)
  pac_out.set_content(rp)
  urgencia_badge.set_text(f"{urg} · {estado_paciente['estado_clinico']}")
  urgencia_badge.classes(
      replace=f"text-xs font-bold px-3 py-1 rounded-full border {badge_cls}"
  )
  sincronizar_iframe_3d()
  ui.notify(
      f"SAM actualizó el prediagnóstico de {estado_paciente['nombre']}",
      type="positive",
  )


btn_run.on("click", on_run)

ui.run(
    title="SAM | Sistema de Asistencia Médica",
    port=int(os.environ.get("PORT", 8080)),
)
