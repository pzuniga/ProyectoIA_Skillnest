
"""
Grafo de supervision humana para el versionado
de prompts del Copiloto HCP.

Unidad U2.7 - Seguridad y gobernanza.
Bloque 32 - Matriz de riesgos y versionado de prompts.

Adaptacion del codigo de la profesora y de la
actividad Core de la leccion 63 de SkillNest.
"""

# ============================================================
# 1. IMPORTACIONES
# ============================================================

from typing import TypedDict

import uuid

from langgraph.graph import StateGraph, START, END

from langgraph.checkpoint.memory import InMemorySaver

from langgraph.types import interrupt, Command


# ============================================================
# 2. HUELLAS DE LOS PROMPTS DEL COPILOTO HCP
# ============================================================

HUELLA_ANTERIOR = "fd711c038680"

HUELLA_NUEVA = "3b78789d8110"


# ============================================================
# 3. ESTADO COMPARTIDO DEL GRAFO
# ============================================================

class EstadoDespliegue(TypedDict):

    huella_nueva: str

    aprobado: bool


# ============================================================
# 4. DEFINICION DE LOS NODOS
# ============================================================

# ------------------------------------------------------------
# 4.1. Proponer una nueva version del prompt
# ------------------------------------------------------------

def proponer(estado: EstadoDespliegue):

    print(
        "Nodo proponer. Huella propuesta:",
        estado["huella_nueva"]
    )

    return {}


# ------------------------------------------------------------
# 4.2. Punto de supervision humana
# ------------------------------------------------------------

def supervisar(estado: EstadoDespliegue):

    decision = interrupt({

        "motivo": (
            "Aprobar nueva version del prompt "
            "de sistema del Copiloto HCP"
        ),

        "huella_propuesta": estado["huella_nueva"]

    })

    return {"aprobado": decision}


# ------------------------------------------------------------
# 4.3. Aplicar o rechazar la version propuesta
# ------------------------------------------------------------

def aplicar(estado: EstadoDespliegue):

    if estado["aprobado"]:

        print(
            "Version",
            estado["huella_nueva"],
            "aprobada para su activacion"
        )

    else:

        print(
            "Version",
            estado["huella_nueva"],
            "rechazada"
        )

        print(
            "Se mantiene la version anterior:",
            HUELLA_ANTERIOR
        )

    return {}


# ============================================================
# 5. CONSTRUCCION DEL GRAFO DE SUPERVISION
# ============================================================

grafo = StateGraph(EstadoDespliegue)


# ------------------------------------------------------------
# 5.1. Incorporacion de los nodos
# ------------------------------------------------------------

grafo.add_node("proponer", proponer)

grafo.add_node("supervisar", supervisar)

grafo.add_node("aplicar", aplicar)


# ------------------------------------------------------------
# 5.2. Definicion de las aristas
# ------------------------------------------------------------

grafo.add_edge(START, "proponer")

grafo.add_edge("proponer", "supervisar")

grafo.add_edge("supervisar", "aplicar")

grafo.add_edge("aplicar", END)


# ------------------------------------------------------------
# 5.3. Compilacion del grafo
# ------------------------------------------------------------

app_despliegue = grafo.compile(
    checkpointer=InMemorySaver()
)


# ============================================================
# 6. FUNCIONES AUXILIARES DE SUPERVISION
# ============================================================

# ------------------------------------------------------------
# 6.1. Generar un identificador para cada solicitud
# ------------------------------------------------------------

def nuevo_thread_id(prefijo="despliegue-hcp"):

    return f"{prefijo}-{uuid.uuid4().hex[:8]}"


# ------------------------------------------------------------
# 6.2. Resolver una solicitud de aprobacion pendiente
# ------------------------------------------------------------

def resolver(app, config, aprobar: bool):

    snapshot = app.get_state(config)

    if not snapshot.next:

        raise ValueError(
            "Este proceso no tiene ninguna "
            "aprobacion pendiente"
        )

    return app.invoke(
        Command(resume=aprobar),
        config=config
    )


# ============================================================
# 7. EJECUCION DEL GRAFO DE SUPERVISION
# ============================================================

if __name__ == "__main__":

    print("--- GRAFO DE SUPERVISION DEL COPILOTO HCP ---")


    # ========================================================
    # 7.1. CAMINO DE APROBACION
    # ========================================================

    config = {
        "configurable": {
            "thread_id": nuevo_thread_id()
        }
    }

    estado_inicial = {
        "huella_nueva": HUELLA_NUEVA,
        "aprobado": False
    }

    # Primera ejecucion e interrupcion.

    resultado = app_despliegue.invoke(
        estado_inicial,
        config=config
    )

    print("\nEstado tras primera ejecucion:")

    print(resultado)

    # Recuperar el estado almacenado.

    snapshot = app_despliegue.get_state(config)

    print("\nEstado almacenado:")

    print(snapshot.values)

    print("\nSiguiente nodo pendiente:")

    print(snapshot.next)

    print("\nDetalle de la interrupcion:")

    print(snapshot.interrupts[0].value)

    # Reanudar mediante aprobacion.

    print("\n--- APROBACION DE LA VERSION PROPUESTA ---")

    resultado = resolver(
        app_despliegue,
        config,
        aprobar=True
    )

    print("\nEstado tras la aprobacion:")

    print(resultado)

    # Verificar el estado final.

    snapshot = app_despliegue.get_state(config)

    print("\nEstado final almacenado:")

    print(snapshot.values)

    print("\nNodos pendientes:")

    print(snapshot.next)

    print("\nInterrupciones pendientes:")

    print(snapshot.interrupts)


    # ========================================================
    # 7.2. CAMINO DE RECHAZO
    # ========================================================

    print("\n--- RECHAZO DE LA VERSION PROPUESTA ---")

    config2 = {
        "configurable": {
            "thread_id": nuevo_thread_id()
        }
    }

    # Primera ejecucion e interrupcion.

    resultado = app_despliegue.invoke(
        {
            "huella_nueva": HUELLA_NUEVA,
            "aprobado": False
        },
        config=config2
    )

    print("\nEstado tras primera ejecucion:")

    print(resultado)

    # Verificar la interrupcion.

    snapshot = app_despliegue.get_state(config2)

    print("\nSiguiente nodo pendiente:")

    print(snapshot.next)

    print("\nDetalle de la interrupcion:")

    print(snapshot.interrupts[0].value)

    # Reanudar mediante rechazo.

    resultado = resolver(
        app_despliegue,
        config2,
        aprobar=False
    )

    print("\nEstado tras el rechazo:")

    print(resultado)

    # Verificar el estado final.

    snapshot = app_despliegue.get_state(config2)

    print("\nEstado final almacenado:")

    print(snapshot.values)

    print("\nNodos pendientes:")

    print(snapshot.next)

    print("\nInterrupciones pendientes:")

    print(snapshot.interrupts)
