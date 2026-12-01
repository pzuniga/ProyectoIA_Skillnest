
"""
Verificacion del entorno del Copiloto HCP.

Unidad U2.8 - Gate 2.
Integracion y orquestacion.

Adaptacion del codigo de la leccion 66 de SkillNest.
"""


# ============================================================
# 1. IMPORTACIONES
# ============================================================

import os
import sys

from pathlib import Path

from importlib.metadata import (
    version,
    PackageNotFoundError
)


# ============================================================
# 2. CONFIGURACION DEL PROYECTO
# ============================================================

RAIZ_PROYECTO = Path(__file__).resolve().parents[1]

PAQUETES = [

    "langchain-core",

    "langchain-chroma",

    "langchain-google-genai",

    "langgraph",

    "chromadb",

    "python-dotenv",

    "pytest"

]

VARIABLES = [

    "GEMINI_API_KEY"

]

INDICE_DIR = (
    RAIZ_PROYECTO /
    "vectorstore_iso14067_cs600_ov90"
)


# ============================================================
# 3. CARGA DE VARIABLES DE ENTORNO
# ============================================================

try:

    from dotenv import load_dotenv

    load_dotenv(RAIZ_PROYECTO / ".env")

except ImportError:

    pass


# ============================================================
# 4. VERIFICACION DEL ENTORNO
# ============================================================

if __name__ == "__main__":

    problemas = []

    print("--- VERIFICACION DEL ENTORNO COPILOTO HCP ---")


    # --------------------------------------------------------
    # 4.1. Version de Python
    # --------------------------------------------------------

    print("\n--- VERSION DE PYTHON ---")

    print("Python:", sys.version.split()[0])

    if sys.version_info < (3, 10):

        problemas.append(
            "Usar Python 3.10 o superior"
        )


    # --------------------------------------------------------
    # 4.2. Dependencias instaladas
    # --------------------------------------------------------

    print("\n--- DEPENDENCIAS ---")

    for paquete in PAQUETES:

        try:

            print(f"{paquete}: {version(paquete)}")

        except PackageNotFoundError:

            print(f"{paquete}: NO instalado")

            problemas.append(
                f"Instalar {paquete}"
            )


    # --------------------------------------------------------
    # 4.3. Variables de entorno
    # --------------------------------------------------------

    print("\n--- VARIABLES DE ENTORNO ---")

    for nombre in VARIABLES:

        estado = (
            "definida"
            if os.getenv(nombre)
            else "FALTA"
        )

        print(f"{nombre}: {estado}")

        if estado == "FALTA":

            problemas.append(
                f"Definir {nombre} en el archivo .env"
            )


    # --------------------------------------------------------
    # 4.4. Indice vectorial persistido
    # --------------------------------------------------------

    print("\n--- INDICE VECTORIAL ---")

    print("Directorio:", INDICE_DIR)

    if INDICE_DIR.is_dir() and any(INDICE_DIR.iterdir()):

        print("Indice persistido: OK")

    else:

        print("Indice persistido: NO existe o esta vacio")

        problemas.append(
            "Indexar el corpus normativo"
        )


    # --------------------------------------------------------
    # 4.5. Resultado de la verificacion
    # --------------------------------------------------------

    print("\n--- RESULTADO ---")

    if problemas:

        print(
            "Pendiente:",
            "; ".join(problemas)
        )

        sys.exit(1)

    print("Entorno listo para el ensayo del Gate 2")
