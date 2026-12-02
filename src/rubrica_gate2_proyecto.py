"""
Autoevaluacion del Copiloto HCP.

Unidad U2.8 - Gate 2.
Integracion y orquestacion.

Calculo de la puntuacion ponderada
y revision de criterios no compensables.
"""


# ============================================================
# 1. DIMENSIONES DE EVALUACION
# ============================================================

rubrica = [

    {
        "dimension": "Pipeline RAG funcional",
        "peso": 25,
        "evaluacion": 90
    },

    {
        "dimension": "Calidad de recuperacion y citacion",
        "peso": 15,
        "evaluacion": 70
    },

    {
        "dimension": "Costo, latencia y checklist operativo",
        "peso": 10,
        "evaluacion": 95
    },

    {
        "dimension": "Personalizacion justificada",
        "peso": 15,
        "evaluacion": 95
    },

    {
        "dimension": "Observabilidad y trazabilidad",
        "peso": 15,
        "evaluacion": 95
    },

    {
        "dimension": "Seguridad, versionado y gobernanza",
        "peso": 20,
        "evaluacion": 85
    }

]


# ============================================================
# 2. CRITERIOS NO COMPENSABLES
# ============================================================

criterios_nc = {

    "NC01": "CUMPLE",

    "NC02": "CUMPLE",

    "NC03": "CUMPLE",

    "NC04": "CUMPLE"

}


UMBRAL_APROBACION = 80


# ============================================================
# 3. CALCULO DE LA PUNTUACION PONDERADA
# ============================================================

def calcular_puntuacion(rubrica):

    total = 0

    for dimension in rubrica:

        aporte = (
            dimension["peso"]
            * dimension["evaluacion"]
            / 100
        )

        total += aporte

    return total


# ============================================================
# 4. VERIFICACION DE CRITERIOS NO COMPENSABLES
# ============================================================

def verificar_no_compensables(criterios):

    return all(

        estado == "CUMPLE"

        for estado in criterios.values()

    )


# ============================================================
# 5. PRESENTACION DE LA AUTOEVALUACION
# ============================================================

if __name__ == "__main__":

    print("--- AUTOEVALUACION GATE 2 ---")

    print("Proyecto: Copiloto HCP")

    print("Estado: autoevaluacion preliminar")

    print("\n--- DIMENSIONES DE EVALUACION ---")

    for dimension in rubrica:

        aporte = (
            dimension["peso"]
            * dimension["evaluacion"]
            / 100
        )

        print("\nDimension:", dimension["dimension"])

        print("Peso:", dimension["peso"])

        print("Evaluacion:", dimension["evaluacion"])

        print(f"Aporte ponderado: {aporte:.2f}")


    puntuacion = calcular_puntuacion(rubrica)


    print("\n--- CRITERIOS NO COMPENSABLES ---")

    for criterio, estado in criterios_nc.items():

        print(criterio, "-", estado)


    cumple_nc = verificar_no_compensables(
        criterios_nc
    )


    print("\n--- RESULTADO GENERAL ---")

    print(f"Puntuacion ponderada: {puntuacion:.2f}")

    print("Umbral requerido:", UMBRAL_APROBACION)

    print("Criterios no compensables:", cumple_nc)


    if puntuacion >= UMBRAL_APROBACION and cumple_nc:

        print("Resultado: CUMPLE AUTOEVALUACION")

    else:

        print("Resultado: PENDIENTE DE VALIDACION FINAL")
