"""
Consulta interactiva del Copiloto HCP.

Unidad U2.8 - Gate 2.
Integracion y orquestacion.

Permite realizar preguntas libres utilizando
el servicio RAG con supervision humana.
"""


# ============================================================
# 1. IMPORTACIONES
# ============================================================

from pathlib import Path

from dotenv import load_dotenv

from .consulta_rag_proyecto import (
    cargar_indice
)

from .grafo_supervision_rag_proyecto import (
    ServicioRAGSupervisado
)

from .ensayo_gate2_proyecto import (
    mostrar_resultado,
    mostrar_fuentes,
    solicitar_decision
)


# ============================================================
# 2. CONFIGURACION
# ============================================================

RAIZ = Path(__file__).resolve().parents[1]

VECTORSTORE = (
    RAIZ / "vectorstore_iso14067_cs600_ov90"
)

K = 3


# ============================================================
# 3. CONSULTA INTERACTIVA
# ============================================================

def main():

    load_dotenv(RAIZ / ".env")

    print("=" * 60)

    print("COPILOTO HCP - GATE 2")

    print("Consulta normativa NCh-ISO 14067:2019")

    print("=" * 60)

    print("\nLas consultas utilizan Gemini.")

    permiso = input(
        "Autoriza el uso de la API? (s/n): "
    ).strip().lower()

    if permiso != "s":

        print("Consulta no autorizada.")

        return

    try:

        vectorstore = cargar_indice(VECTORSTORE)

        servicio = ServicioRAGSupervisado()

        while True:

            print("\n" + "=" * 60)

            pregunta = input(
                "\nIngrese su pregunta (o salir): "
            ).strip()

            if pregunta.lower() == "salir":

                print("Sesion finalizada.")

                break

            # ------------------------------------------------
            # 3.1. Ejecutar el servicio RAG supervisado
            # ------------------------------------------------

            resultado = servicio.consultar(

                vectorstore=vectorstore,

                pregunta=pregunta,

                k=K,

                permiso_api=True

            )

            mostrar_resultado(resultado)

            # ------------------------------------------------
            # 3.2. Revision tecnica del borrador
            # ------------------------------------------------

            if resultado["estado"] == "pendiente_aprobacion":

                thread_id = resultado[
                    "supervision"
                ]["thread_id"]

                borrador = (
                    servicio.obtener_borrador_revision(
                        thread_id
                    )
                )

                print("\n--- BORRADOR PARA REVISION ---")

                print(borrador["respuesta"])

                print("\n--- FUENTES CITADAS ---")

                mostrar_fuentes(borrador["fuentes"])

                print(
                    "\nContraste el borrador con las "
                    "fuentes normativas antes de aprobar."
                )

                # --------------------------------------------
                # 3.3. Decision humana
                # --------------------------------------------

                decision = solicitar_decision()

                resultado = servicio.resolver_revision(

                    thread_id,

                    aprobar=decision

                )

                mostrar_resultado(resultado)

                # --------------------------------------------
                # 3.4. Presentar el resultado final
                # --------------------------------------------

                if resultado["estado"] == "ok":

                    print("\n--- RESPUESTA LIBERADA ---")

                    print(resultado["respuesta"])

                    mostrar_fuentes(resultado["fuentes"])

                elif resultado["estado"] == "rechazado":

                    print("\nRespuesta rechazada y retenida.")

    except (KeyboardInterrupt, EOFError):

        print("\nSesion interrumpida.")

    except Exception as error:

        print(
            "\nError controlado:",
            type(error).__name__
        )


# ============================================================
# 4. EJECUCION
# ============================================================

if __name__ == "__main__":

    main()
