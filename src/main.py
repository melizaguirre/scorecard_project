from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML
from database import get_connection
from metricas import obtener_metricas_empresa

BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = BASE_DIR / "templates"
OUTPUT_DIR = BASE_DIR / "output"

OUTPUT_DIR.mkdir(exist_ok=True)


def money(value):
    return f"{float(value or 0):,.2f}"


conexion = get_connection()
cursor = conexion.cursor(dictionary=True)

cursor.execute("SELECT id, nombre FROM sectores ORDER BY id")
sectores = cursor.fetchall()

print("\nSeleccione un sector:")

for sector in sectores:
    print(f"{sector['id']}. {sector['nombre']}")

sector_id = int(input("\nIngrese el número del sector: "))

cursor.execute("""
    SELECT rtn, empresa
    FROM procesos
    WHERE sector_id = %s
    GROUP BY rtn, empresa
    ORDER BY empresa
""", (sector_id,))

empresas = cursor.fetchall()

if not empresas:
    print("No hay empresas registradas en este sector.")
    exit()

print("\nEmpresas encontradas:")

for i, empresa in enumerate(empresas, start=1):
    print(f"{i}. {empresa['empresa']} - RTN: {empresa['rtn']}")

opcion = int(input("\nSeleccione una empresa: "))

rtn_seleccionado = empresas[opcion - 1]["rtn"]

cursor.close()
conexion.close()

metricas = obtener_metricas_empresa(rtn_seleccionado)

if metricas is None:
    print("No se encontró información para ese RTN.")
    exit()

env = Environment(loader=FileSystemLoader(TEMPLATES_DIR))
template = env.get_template("scorecard.html")

html_out = template.render(
    empresa_nombre=metricas["empresa_nombre"],
    rtn=metricas["rtn"],
    sector_principal=metricas["sector_principal"],
    num_procesos=metricas["num_procesos"],
    monto_total=money(metricas["monto_total"]),
    monto_promedio=money(metricas["monto_promedio"]),
    promedio_procesos=round(metricas["promedio_procesos"], 2),
    promedio_monto=money(metricas["promedio_monto"]),
    score_final=metricas["score_final"],
    top_sectores=metricas["top_sectores"],
    insight=metricas["insight"]
)

output_html = OUTPUT_DIR / f"scorecard_{rtn_seleccionado}.html"
output_pdf = OUTPUT_DIR / f"scorecard_{rtn_seleccionado}.pdf"

with open(output_html, "w", encoding="utf-8") as f:
    f.write(html_out)

HTML(string=html_out, base_url=str(TEMPLATES_DIR)).write_pdf(output_pdf)

print("\nAnálisis generado correctamente.")
print(f"HTML generado en: {output_html}")
print(f"PDF generado en: {output_pdf}")