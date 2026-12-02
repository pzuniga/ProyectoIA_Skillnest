
"""
Auditoria de privacidad del Copiloto HCP.

Unidad U2.8 - Gate 2.
Integracion y orquestacion.

Criterio no compensable NC03:
Los registros no deben contener informacion
personal identificable ni contenido sensible
en texto plano.

Aplicacion de los contenidos de logging,
seguridad y gobernanza del Modulo 2 de SkillNest.
"""


# ============================================================
# 1. IMPORTACIONES
# ============================================================

import json
import re

from pathlib import Path


# ============================================================
# 2. CONFIGURACION DEL PROYECTO
# ============================================================

RAIZ = Path(__file__).resolve().parents[1]

ARCHIVOS_LOG = [

    RAIZ / "rag_logs_proyecto.jsonl",

    RAIZ / "docs" / "trazas_hcp.jsonl",

    RAIZ / "docs" / "eventos_hcp.jsonl",

    RAIZ / "docs" / "aprobaciones_hcp.jsonl",

    RAIZ / "docs" / "registros_hcp.jsonl",

    RAIZ / "docs" / "evidencias" / "RAG"
    / "registros_latencia_costo.jsonl",

    RAIZ / "docs" / "evidencias" / "Gate2"
    / "ensayo_funcional_gate2.jsonl",

    RAIZ / "docs" / "evidencias" / "Gate2"
    / "ensayo_validacion_gate2.jsonl",

    RAIZ / "registros_latencia_costo.jsonl",

    RAIZ / "trazas_agente.jsonl"

]


# ============================================================
# 3. CAMPOS Y PATRONES POTENCIALMENTE SENSIBLES
# ============================================================

# ------------------------------------------------------------
# 3.1. Campos de riesgo
# ------------------------------------------------------------

CAMPOS_RIESGO = {

    "pregunta",
    "consulta",
    "entrada",
    "respuesta",
    "respuesta_final",
    "respuesta_generada",
    "prompt",
    "contexto",
    "argumentos",
    "input",
    "output",
    "email",
    "correo",
    "rut",
    "telefono",
    "direccion",
    "password",
    "api_key"

}


# ------------------------------------------------------------
# 3.2. Patrones de informacion personal
# ------------------------------------------------------------

PATRONES_PII = {

    "pii_correo":
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",

    "pii_rut":
        r"(?<!\d)(?:\d{1,2}\.\d{3}\.\d{3}|\d{7,8})-[0-9Kk]\b",

    "pii_telefono":
        r"(?<!\d)\+56[\s-]?[2-9](?:[\s-]?\d){8}(?!\d)"

}


# ============================================================
# 4. IDENTIFICACION DE CAMPOS DE RIESGO
# ============================================================

def detectar_campos_riesgo(registro, campo_padre=""):

    """
    Recorre un registro e identifica campos
    potencialmente sensibles y patrones basicos
    de informacion personal.

    No devuelve los valores almacenados.
    """

    campos_detectados = []

    # --------------------------------------------------------
    # 4.1. Revisar diccionarios
    # --------------------------------------------------------

    if isinstance(registro, dict):

        for clave, valor in registro.items():

            clave_normalizada = clave.lower()

            # Identificar tarifas numericas.
            # No corresponden a entradas del usuario.

            es_tarifa = (

                campo_padre == "tarifas_usd_por_millon"

                and clave_normalizada in ("entrada", "salida")

                and type(valor) in (int, float)

            )

            # Identificar campos de riesgo no vacios.

            if clave_normalizada in CAMPOS_RIESGO:

                if (
                    valor not in (None, "", [], {})
                    and not es_tarifa
                ):

                    campos_detectados.append(
                        clave_normalizada
                    )

            # Revisar estructuras anidadas.

            campos_detectados.extend(

                detectar_campos_riesgo(
                    valor,
                    clave_normalizada
                )

            )

    # --------------------------------------------------------
    # 4.2. Revisar listas
    # --------------------------------------------------------

    elif isinstance(registro, list):

        for elemento in registro:

            campos_detectados.extend(

                detectar_campos_riesgo(
                    elemento,
                    campo_padre
                )

            )

    # --------------------------------------------------------
    # 4.3. Revisar valores de texto
    # --------------------------------------------------------

    elif isinstance(registro, str):

        for nombre, patron in PATRONES_PII.items():

            if re.search(patron, registro):

                campos_detectados.append(nombre)

    # --------------------------------------------------------
    # 4.4. Eliminar alertas repetidas
    # --------------------------------------------------------

    return sorted(set(campos_detectados))


# ============================================================
# 5. AUDITORIA DE UN ARCHIVO JSONL
# ============================================================

def auditar_archivo(ruta):

    """
    Lee un archivo JSONL linea por linea
    e identifica registros con campos de riesgo.
    """

    ruta = Path(ruta)

    # Permitir archivos dentro y fuera del proyecto.
    # Esto facilita las pruebas con archivos temporales.

    try:

        nombre_archivo = str(ruta.relative_to(RAIZ))

    except ValueError:

        nombre_archivo = str(ruta)

    resultado = {

        "archivo": nombre_archivo,

        "total_registros": 0,

        "registros_con_alertas": 0,

        "errores_json": 0,

        "hallazgos": [],

        "estado": "pendiente"

    }

    # Verificar que el archivo exista.

    if not ruta.is_file():

        resultado["estado"] = "no_encontrado"

        return resultado

    # Abrir el archivo sin modificar su contenido.

    try:

        with ruta.open("r", encoding="utf-8") as archivo:

            for numero_linea, linea in enumerate(
                archivo,
                start=1
            ):

                # Ignorar lineas vacias.

                if not linea.strip():

                    continue

                resultado["total_registros"] += 1

                # Convertir la linea JSON en un diccionario.

                try:

                    registro = json.loads(linea)

                except json.JSONDecodeError:

                    resultado["errores_json"] += 1

                    continue

                if not isinstance(registro, dict):

                    resultado["errores_json"] += 1

                    continue

                # Identificar campos de riesgo y PII.

                campos = detectar_campos_riesgo(registro)

                if campos:

                    resultado["registros_con_alertas"] += 1

                    resultado["hallazgos"].append({

                        "linea": numero_linea,

                        "campos": campos

                    })

    except (OSError, UnicodeError):

        resultado["estado"] = "error_lectura"

        return resultado

    # Determinar el estado de la auditoria.

    if resultado["total_registros"] == 0:

        resultado["estado"] = "sin_registros"

    elif (
        resultado["registros_con_alertas"] > 0
        or resultado["errores_json"] > 0
    ):

        resultado["estado"] = "requiere_revision"

    else:

        resultado["estado"] = "sin_alertas"

    return resultado


# ============================================================
# 6. AUDITORIA DE LOS REGISTROS DEL PROYECTO
# ============================================================

def auditar_registros():

    resultados = []

    for ruta in ARCHIVOS_LOG:

        resultado = auditar_archivo(ruta)

        resultados.append(resultado)

    return resultados


# ============================================================
# 7. PRESENTACION DE RESULTADOS
# ============================================================

def mostrar_resultados(resultados):

    print("\n--- AUDITORIA DE PRIVACIDAD NC03 ---")

    total_registros = 0

    total_alertas = 0

    total_errores = 0

    for resultado in resultados:

        print("\nArchivo:", resultado["archivo"])

        print("Estado:", resultado["estado"])

        print(
            "Registros:",
            resultado["total_registros"]
        )

        print(
            "Registros con alertas:",
            resultado["registros_con_alertas"]
        )

        print(
            "Errores JSON:",
            resultado["errores_json"]
        )

        total_registros += resultado["total_registros"]

        total_alertas += resultado["registros_con_alertas"]

        total_errores += resultado["errores_json"]

        # Mostrar la ubicacion del hallazgo,
        # pero nunca su contenido original.

        for hallazgo in resultado["hallazgos"]:

            print(

                "  Linea:",

                hallazgo["linea"],

                "| Campos y patrones:",

                ", ".join(hallazgo["campos"])

            )

    print("\n--- RESUMEN GENERAL ---")

    print("Archivos considerados:", len(resultados))

    print("Registros inspeccionados:", total_registros)

    print("Registros con alertas:", total_alertas)

    print("Errores JSON:", total_errores)


# ============================================================
# 8. EJECUCION DEL MODULO
# ============================================================

if __name__ == "__main__":

    resultados = auditar_registros()

    mostrar_resultados(resultados)

    if any(
        r["estado"] != "sin_alertas"
        for r in resultados
    ):

        raise SystemExit(1)
