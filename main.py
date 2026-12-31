import html
import sys
from datetime import datetime, timedelta, timezone
import xml.etree.ElementTree as ET
import requests

API_URL = "https://retrotv.live/wp-json/infinity/v1/schedule"
CHANNEL_ID = "RetroTV.cr"
CHANNEL_NAME = "Retro TV Costa Rica"
OUTPUT_FILE = "retrotv_epg.xml"

# Mapa de días de la API al índice de Python (0 = lunes, 6 = domingo)
DIAS_MAP = {
    "mon": 0,
    "tue": 1,
    "wed": 2,
    "thu": 3,
    "fri": 4,
    "sat": 5,
    "sun": 6,
}


def generar_epg():
    # 1. Obtener los datos desde la API
    headers = {"User-Agent": "Mozilla/5.0"}
    respuesta = requests.get(API_URL, headers=headers, timeout=15)
    respuesta.raise_for_status()
    payload = respuesta.json()
    datos = payload.get("data", []) if isinstance(payload, dict) else []

    if not datos:
        print("Error: la API no devolvió programas en 'data'.", file=sys.stderr)
        sys.exit(1)

    # 2. Calcular las fechas de la semana actual en hora de Costa Rica (UTC-6)
    tz_cr = timezone(timedelta(hours=-6))
    ahora = datetime.now(tz_cr)
    inicio_semana = (ahora - timedelta(days=ahora.weekday())).replace(
        hour=0, minute=0, second=0, microsecond=0
    )

    # 3. Crear estructura base XMLTV
    tv = ET.Element("tv", {"generator-info-name": "RetroTV-EPG-Generator"})
    channel = ET.SubElement(tv, "channel", id=CHANNEL_ID)
    ET.SubElement(channel, "display-name").text = CHANNEL_NAME

    programas = []

    # 4. Generar programación para la semana actual (0) y la siguiente (7)
    for desplazamiento_semana in [0, 7]:
        for item in datos:
            dia_str = (item.get("day") or "").strip().lower()
            inicio_str = (item.get("start") or "").strip()
            fin_str = (item.get("end") or "").strip()

            if dia_str not in DIAS_MAP or not inicio_str or not fin_str:
                continue

            try:
                hora_ini, min_ini = map(int, inicio_str.split(":"))
                hora_fin, min_fin = map(int, fin_str.split(":"))
            except ValueError:
                continue

            fecha_base = inicio_semana + timedelta(
                days=desplazamiento_semana + DIAS_MAP[dia_str]
            )
            dt_inicio = fecha_base.replace(hour=hora_ini, minute=min_ini)
            dt_fin = fecha_base.replace(hour=hora_fin, minute=min_fin)

            # Si el programa termina a medianoche o al día siguiente
            if dt_fin <= dt_inicio:
                dt_fin += timedelta(days=1)

            titulo = html.unescape((item.get("title") or "Sin título").strip())
            descripcion = html.unescape((item.get("description") or "").strip())
            imagen = (item.get("image_url") or "").strip()

            programas.append((dt_inicio, dt_fin, titulo, descripcion, imagen))

    if not programas:
        print("Error: no se pudo procesar ningún programa válido.", file=sys.stderr)
        sys.exit(1)

    programas.sort(key=lambda p: p[0])

    for dt_inicio, dt_fin, titulo, descripcion, imagen in programas:
        prog = ET.SubElement(
            tv,
            "programme",
            {
                "start": dt_inicio.strftime("%Y%m%d%H%M%S %z"),
                "stop": dt_fin.strftime("%Y%m%d%H%M%S %z"),
                "channel": CHANNEL_ID,
            },
        )
        ET.SubElement(prog, "title", lang="es").text = titulo
        if descripcion:
            ET.SubElement(prog, "desc", lang="es").text = descripcion
        if imagen:
            ET.SubElement(prog, "icon", src=imagen)

    # 5. Guardar archivo XMLTV con formato legible
    tree = ET.ElementTree(tv)
    ET.indent(tree, space="  ")
    tree.write(OUTPUT_FILE, encoding="utf-8", xml_declaration=True)
    print(f"EPG generado correctamente: {OUTPUT_FILE} ({len(programas)} programas)")


if __name__ == "__main__":
    generar_epg()

