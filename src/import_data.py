import csv
from pathlib import Path
from database import get_connection

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "HC1_datos_2025"

conexion = get_connection()
cursor = conexion.cursor()


def limpiar_rtn(rtn):
    if not rtn:
        return None
    return rtn.replace("HN-RTN-", "").strip()


def detectar_sector(nombre):
    nombre = nombre.lower()

    if any(x in nombre for x in ["banco", "seguros", "financiera"]):
        return 1

    if any(x in nombre for x in ["legal", "abogado", "juridico", "jurídico"]):
        return 2

    if any(x in nombre for x in ["farmacia", "medico", "médico", "hospital", "clinica", "clínica", "salud", "laboratorio"]):
        return 3

    if any(x in nombre for x in ["energia", "energía", "industrial", "electric", "combustible"]):
        return 4

    if any(x in nombre for x in ["construccion", "construcción", "inmobiliaria", "ingenieria", "ingeniería", "obra"]):
        return 5

    if any(x in nombre for x in ["agro", "alimento", "ganader", "agricola", "agrícola"]):
        return 6

    if any(x in nombre for x in ["comercial", "ventas", "distribuidora", "tienda"]):
        return 7

    return 8


def insertar_empresa(rtn, nombre):
    if not rtn or not nombre:
        return

    sector_id = detectar_sector(nombre)

    cursor.execute("""
        INSERT IGNORE INTO empresas (rtn, nombre, sector_id)
        VALUES (%s, %s, %s)
    """, (rtn, nombre, sector_id))


def importar_empresas():
    archivos = ["con_suppliers.csv", "awa_suppliers.csv"]

    for archivo_nombre in archivos:
        archivo = DATA_DIR / archivo_nombre

        with open(archivo, newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            for row in reader:
                columnas = row.keys()

                rtn = None
                nombre = None

                for col in columnas:
                    if col.endswith("/id"):
                        rtn = limpiar_rtn(row.get(col))

                    if col.endswith("/name"):
                        nombre = row.get(col)

                insertar_empresa(rtn, nombre)


def importar_contratos():
    contratos_file = DATA_DIR / "contracts.csv"
    suppliers_file = DATA_DIR / "con_suppliers.csv"

    suppliers = {}

    with open(suppliers_file, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            ocid = row.get("ocid")

            rtn = None
            nombre = None

            for col in row.keys():
                if col.endswith("/id"):
                    rtn = limpiar_rtn(row.get(col))

                if col.endswith("/name"):
                    nombre = row.get(col)

            suppliers[ocid] = {
                "rtn": rtn,
                "nombre": nombre
            }

    with open(contratos_file, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            ocid = row.get("ocid")
            proveedor = suppliers.get(ocid, {})

            monto = row.get("contracts/0/value/amount")

            try:
                monto = float(monto) if monto else 0
            except:
                monto = 0

            cursor.execute("""
                INSERT INTO contratos (
                    ocid,
                    contrato_id,
                    rtn_empresa,
                    nombre_empresa,
                    comprador,
                    titulo,
                    monto,
                    moneda,
                    fecha_firma,
                    descripcion
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                ocid,
                row.get("contracts/0/id"),
                proveedor.get("rtn"),
                proveedor.get("nombre"),
                row.get("contracts/0/buyer/name"),
                row.get("contracts/0/title"),
                monto,
                row.get("contracts/0/value/currency"),
                row.get("contracts/0/dateSigned"),
                row.get("contracts/0/description")
            ))

def importar_procesos():
    awards_file = DATA_DIR / "awards.csv"
    awa_suppliers_file = DATA_DIR / "awa_suppliers.csv"
    contracts_file = DATA_DIR / "contracts.csv"
    parties_file = DATA_DIR / "parties.csv"
    ten_items_file = DATA_DIR / "ten_items.csv"

    awards = list(csv.DictReader(open(awards_file, newline="", encoding="utf-8")))
    suppliers = list(csv.DictReader(open(awa_suppliers_file, newline="", encoding="utf-8")))
    contracts = list(csv.DictReader(open(contracts_file, newline="", encoding="utf-8")))
    parties = list(csv.DictReader(open(parties_file, newline="", encoding="utf-8")))
    items = list(csv.DictReader(open(ten_items_file, newline="", encoding="utf-8")))

    parties_map = {}

    for p in parties:
        roles = str(p.get("parties/0/roles", "")).lower()

        if "supplier" in roles:
            key = (p.get("ocid"), p.get("parties/0/id"))
            parties_map[key] = p.get("parties/0/identifier/id")

    items_map = {}

    for item in items:
        ocid = item.get("ocid")
        items_map[ocid] = {
            "cpv": item.get("tender/items/0/classification/id"),
            "sector": item.get("tender/items/0/classification/description")
        }

    contracts_map = {}

    for c in contracts:
        key = (c.get("ocid"), c.get("contracts/0/awardID"))
        contracts_map[key] = c.get("contracts/0/value/amount")

    cursor.execute("DELETE FROM procesos")

    for s in suppliers:
        ocid = s.get("ocid")
        award_id = s.get("awards/0/id")
        supplier_id = s.get("awards/0/suppliers/0/id")
        empresa = s.get("awards/0/suppliers/0/name")

        rtn = parties_map.get((ocid, supplier_id))
        monto = contracts_map.get((ocid, award_id))

        item_info = items_map.get(ocid, {})
        cpv = item_info.get("cpv")
        sector = item_info.get("sector")

        if not rtn:
            rtn = supplier_id

        try:
            monto = float(monto) if monto else 0
        except:
            monto = 0

        sector_id = detectar_sector((sector or "") + " " + (empresa or ""))

        cursor.execute("""
            INSERT INTO procesos (
                award_id,
                empresa,
                rtn,
                monto,
                cpv,
                sector,
                sector_id
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            award_id,
            empresa,
            rtn,
            monto,
            cpv,
            sector,
            sector_id
        ))

    print("Procesos importados correctamente.")

importar_empresas()
importar_contratos()
importar_procesos()

conexion.commit()
cursor.close()
conexion.close()

print("Data importada correctamente a MySQL.")