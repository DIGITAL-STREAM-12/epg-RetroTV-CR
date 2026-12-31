import html
import requests
from datetime import datetime, timedelta, timezone
import xml.etree.ElementTree as ET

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
    datos = respuesta.json().get("data", [])

    # 2. Calcular las fechas de la semana actual en hora de Costa Rica (UTC-6)
    tz_cr = timezone(timedelta(hours=-6))
    ahora = datetime.now(tz_cr)
    inicio_semana = ahora - timedelta(days=ahora.weekday())  # Lunes de esta semana

    # 3. Crear estructura base XMLTV
    tv = ET.Element("tv", {"generator-info-name": "RetroTV-EPG-Generator"})
    channel = ET.SubElement(tv, "channel", id=CHANNEL_ID)
    ET.SubElement(channel, "display-name").text = CHANNEL_NAME

    programas_xml = []

    # 4. Generar programación para la semana actual (0) y la siguiente (7 días)
    for desplazamiento_semana in:
        for item in datos:
            dia_str = item.get("day", "").lower()
            if dia_str not in DIAS_MAP:
                continue

            fecha_base = inicio_semana + timedelta(days=DIAS_MAP[dia_str] + desplazamiento_semana)

            # Parsear hora de inicio y fin ("HH:MM")
            h_ini, m_ini = map(int, item["start"].split(":"))
            h_fin, m_fin = map(int, item["end"].split(":"))

            dt_inicio = fecha_base.replace(hour=h_ini, minute=m_ini, second=0, microsecond=0)
            dt_fin = fecha_base.replace(hour=h_fin, minute=m_fin, second=0, microsecond=0)

            # Si termina a las 00:00 (medianoche), corresponde al día siguiente
            if dt_fin <= dt_inicio:
                dt_fin += timedelta(days=1)

            # Limpiar caracteres HTML
            titulo = html.unescape(item.get("title", "Sin título")).strip()
            descripcion = html.unescape(item.get("description", "")).strip()
            imagen = item.get("image_url", "").strip()

            programas_xml.append((dt_inicio, dt_fin, titulo, descripcion, imagen))

    # 5. Ordenar cronológicamente y escribir en el XML
    programas_xml.sort(key=lambda x: x[0])

    for dt_inicio, dt_fin, titulo, descripcion, imagen in programas_xml:
        prog = ET.SubElement(
            tv,
            "programme",
            start=dt_inicio.strftime("%Y%m%d%H%M%S -0600"),
            stop=dt_fin.strftime("%Y%m%d%H%M%S -0600"),
            channel=CHANNEL_ID,
        )
        ET.SubElement(prog, "title", lang="es").text = titulo
        if descripcion:
            ET.SubElement(prog, "desc", lang="es").text = descripcion
        if imagen:
            ET.SubElement(prog, "icon", src=imagen)

    # 6. Guardar archivo formateado en la raíz del repositorio
    tree = ET.ElementTree(tv)
    ET.indent(tree, space="  ")
    tree.write(OUTPUT_FILE, encoding="utf-8", xml_declaration=True)
    print(f"Archivo '{OUTPUT_FILE}' generado con {len(programas_xml)} programas.")

if __name__ == "__main__":
    generar_epg()

