from database import get_connection


def obtener_metricas_empresa(rtn):
    conexion = get_connection()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute("""
        SELECT 
            empresa,
            rtn,
            award_id,
            monto,
            sector
        FROM procesos
        WHERE rtn = %s
    """, (rtn,))

    datos = cursor.fetchall()

    if not datos:
        cursor.close()
        conexion.close()
        return None

    empresa_nombre = datos[0]["empresa"]

    awards_unicos = set()
    monto_total = 0
    montos = []
    conteo_sectores = {}

    for row in datos:
        awards_unicos.add(row["award_id"])

        monto = float(row["monto"] or 0)
        monto_total += monto
        montos.append(monto)

        sector = row["sector"] or "No disponible"
        conteo_sectores[sector] = conteo_sectores.get(sector, 0) + 1

    num_procesos = len(awards_unicos)
    monto_promedio = sum(montos) / len(montos) if montos else 0

    top_sectores = sorted(
        conteo_sectores.items(),
        key=lambda x: x[1],
        reverse=True
    )[:5]

    sector_principal = top_sectores[0][0] if top_sectores else "No disponible"

    cursor.execute("""
        SELECT 
            rtn,
            COUNT(DISTINCT award_id) AS num_procesos,
            SUM(monto) AS monto_total,
            AVG(monto) AS monto_promedio
        FROM procesos
        WHERE sector = %s
        GROUP BY rtn
    """, (sector_principal,))

    mercado = cursor.fetchall()

    promedio_procesos = (
        sum(float(x["num_procesos"] or 0) for x in mercado) / len(mercado)
        if mercado else 0
    )

    promedio_monto = (
        sum(float(x["monto_promedio"] or 0) for x in mercado) / len(mercado)
        if mercado else 0
    )

    score_procesos = min((num_procesos / promedio_procesos) * 50, 50) if promedio_procesos > 0 else 0

    ratio_monto = monto_promedio / promedio_monto if promedio_monto > 0 else 0

    if ratio_monto >= 1:
        score_monto = 50
    else:
        score_monto = ratio_monto * 50

    score_final = round(score_procesos + score_monto, 2)

    if num_procesos > promedio_procesos and monto_promedio < promedio_monto:
        insight = (
            "La empresa presenta una alta experiencia en su sector principal, "
            "con una participación superior al promedio del mercado. Sin embargo, "
            "su monto promedio adjudicado se encuentra por debajo del estándar sectorial."
        )
    elif num_procesos > promedio_procesos and monto_promedio >= promedio_monto:
        insight = (
            "La empresa muestra una posición competitiva sólida: participa más que el "
            "promedio del mercado y obtiene montos promedio iguales o superiores al sector."
        )
    else:
        insight = (
            "La empresa tiene oportunidades de fortalecimiento tanto en experiencia acumulada "
            "como en valor promedio adjudicado frente a otras empresas del mismo sector."
        )

    cursor.close()
    conexion.close()

    return {
        "empresa_nombre": empresa_nombre,
        "rtn": rtn,
        "sector_principal": sector_principal,
        "num_procesos": num_procesos,
        "monto_total": monto_total,
        "monto_promedio": monto_promedio,
        "promedio_procesos": promedio_procesos,
        "promedio_monto": promedio_monto,
        "score_final": score_final,
        "top_sectores": top_sectores,
        "insight": insight
    }