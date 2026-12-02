
"""
Grafo de supervision humana de respuestas RAG.

Proyecto: Copiloto HCP.
Unidad U2.8 - Gate 2.
Integracion y orquestacion.

Version: 0.2.0

Mitigacion de riesgos R01, R02 y R10.

Adaptacion del patron de supervision humana
desarrollado durante el Bloque 32 de SkillNest.
"""


# ============================================================
# 1. IMPORTACIONES
# ============================================================

from copy import deepcopy
from typing import TypedDict, Any

from langgraph.graph import StateGraph, START, END

from langgraph.checkpoint.memory import InMemorySaver

from langgraph.types import interrupt

from .servicio_rag_proyecto import (
    ejecutar_servicio_rag
)

from .grafo_supervision_proyecto import (
    nuevo_thread_id,
    resolver
)

from .logs_rag_proyecto import (
    logger,
    trace_id_var
)


# ============================================================
# 2. CONFIGURACION
# ============================================================

VERSION_ORQUESTACION = "0.2.0"

RIESGOS_SUPERVISADOS = [
    "R01",
    "R02",
    "R10"
]

CRITERIOS_REVISION = [
    "Cobertura documental suficiente",
    "Correspondencia entre afirmaciones y fuentes",
    "Distincion entre requisitos, recomendaciones y permisos",
    "Inclusion de condiciones y excepciones metodologicas"
]


# ============================================================
# 3. ESTADO COMPARTIDO
# ============================================================

class EstadoSupervisionRAG(TypedDict):

    resultado: dict[str, Any]

    aprobado: bool | None


# ============================================================
# 4. REGISTRO DE EVENTOS DE SUPERVISION
# ============================================================

def registrar_supervision(
    resultado,
    evento,
    thread_id=None
):

    token = trace_id_var.set(
        resultado["trace_id"]
    )

    try:

        logger.info(
            evento,
            extra={
                "extra_data": {
                    "evento": evento,
                    "thread_id": thread_id,
                    "riesgos": RIESGOS_SUPERVISADOS,
                    "estado": resultado["estado"]
                }
            }
        )

    finally:

        trace_id_var.reset(token)


# ============================================================
# 5. NODOS DEL GRAFO
# ============================================================

# ------------------------------------------------------------
# 5.1. Preparar el borrador para revision
# ------------------------------------------------------------

def proponer(estado: EstadoSupervisionRAG):

    resultado = deepcopy(
        estado["resultado"]
    )

    resultado["estado"] = (
        "pendiente_aprobacion"
    )

    resultado["supervision"] = {
        "requiere_aprobacion": True,
        "estado_aprobacion": "pendiente",
        "riesgos": RIESGOS_SUPERVISADOS
    }

    return {
        "resultado": resultado
    }


# ------------------------------------------------------------
# 5.2. Interrumpir el flujo
# ------------------------------------------------------------

def supervisar(estado: EstadoSupervisionRAG):

    resultado = estado["resultado"]

    decision = interrupt({

        "motivo": (
            "Revision tecnica de la respuesta normativa "
            "del Copiloto HCP"
        ),

        "trace_id": resultado["trace_id"],

        "riesgos": RIESGOS_SUPERVISADOS,

        "criterios_revision": CRITERIOS_REVISION

    })

    # No aceptar valores ambiguos, como "si" o 1.

    if type(decision) is not bool:

        raise ValueError(
            "La decision debe ser True o False."
        )

    return {
        "aprobado": decision
    }


# ------------------------------------------------------------
# 5.3. Aplicar la decision humana
# ------------------------------------------------------------

def aplicar(estado: EstadoSupervisionRAG):

    resultado = deepcopy(
        estado["resultado"]
    )

    if estado["aprobado"] is True:

        resultado["estado"] = "ok"

        resultado["supervision"][
            "estado_aprobacion"
        ] = "aprobado"

    else:

        resultado["estado"] = "rechazado"

        # Impedir la liberacion de la respuesta.

        resultado["respuesta"] = None

        resultado["fuentes"] = []

        resultado["supervision"][
            "estado_aprobacion"
        ] = "rechazado"

    return {
        "resultado": resultado
    }


# ============================================================
# 6. CONSTRUCCION DEL GRAFO
# ============================================================

def construir_grafo_supervision():

    grafo = StateGraph(
        EstadoSupervisionRAG
    )

    grafo.add_node(
        "proponer",
        proponer
    )

    grafo.add_node(
        "supervisar",
        supervisar
    )

    grafo.add_node(
        "aplicar",
        aplicar
    )

    grafo.add_edge(
        START,
        "proponer"
    )

    grafo.add_edge(
        "proponer",
        "supervisar"
    )

    grafo.add_edge(
        "supervisar",
        "aplicar"
    )

    grafo.add_edge(
        "aplicar",
        END
    )

    return grafo.compile(
        checkpointer=InMemorySaver()
    )


# ============================================================
# 7. SERVICIO RAG SUPERVISADO
# ============================================================

class ServicioRAGSupervisado:

    def __init__(self):

        self.app = construir_grafo_supervision()


    # --------------------------------------------------------
    # 7.1. Configuracion del hilo
    # --------------------------------------------------------

    def _config(self, thread_id):

        return {
            "configurable": {
                "thread_id": thread_id
            }
        }


    # --------------------------------------------------------
    # 7.2. Ejecutar una nueva consulta
    # --------------------------------------------------------

    def consultar(
        self,
        vectorstore,
        pregunta,
        k=3,
        chat_model=None,
        permiso_api=False
    ):

        resultado = ejecutar_servicio_rag(
            vectorstore=vectorstore,
            pregunta=pregunta,
            k=k,
            chat_model=chat_model,
            permiso_api=permiso_api
        )

        resultado["version_orquestacion"] = (
            VERSION_ORQUESTACION
        )

        # Los estados de bloqueo y error no pasan
        # por el grafo de aprobacion.

        if resultado["estado"] != "borrador":

            resultado["supervision"] = {
                "requiere_aprobacion": False,
                "estado_aprobacion": "no_aplica"
            }

            return resultado

        # Crear un hilo independiente para cada consulta.

        thread_id = nuevo_thread_id(
            "revision-rag-hcp"
        )

        config = self._config(
            thread_id
        )

        # Ejecutar el grafo hasta la interrupcion.

        self.app.invoke(
            {
                "resultado": resultado,
                "aprobado": None
            },
            config=config
        )

        snapshot = self.app.get_state(
            config
        )

        if not snapshot.interrupts:

            raise RuntimeError(
                "El grafo no alcanzo el punto "
                "de supervision obligatorio."
            )

        registrar_supervision(
            snapshot.values["resultado"],
            "revision_rag_pendiente",
            thread_id
        )

        # La respuesta publica no incluye el borrador.

        publico = deepcopy(
            snapshot.values["resultado"]
        )

        publico["respuesta"] = None

        publico["fuentes"] = []

        publico["supervision"][
            "thread_id"
        ] = thread_id

        return publico


    # --------------------------------------------------------
    # 7.3. Consultar el borrador para revision tecnica
    # --------------------------------------------------------

    def obtener_borrador_revision(
        self,
        thread_id
    ):

        config = self._config(
            thread_id
        )

        snapshot = self.app.get_state(
            config
        )

        if not snapshot.interrupts:

            raise ValueError(
                "No existe una revision pendiente."
            )

        resultado = deepcopy(
            snapshot.values["resultado"]
        )

        return resultado


    # --------------------------------------------------------
    # 7.4. Resolver la solicitud de revision
    # --------------------------------------------------------

    def resolver_revision(
        self,
        thread_id,
        aprobar: bool
    ):

        if type(aprobar) is not bool:

            raise ValueError(
                "La aprobacion debe ser True o False."
            )

        config = self._config(
            thread_id
        )

        snapshot = self.app.get_state(
            config
        )

        if not snapshot.interrupts:

            raise ValueError(
                "No existe una aprobacion pendiente."
            )

        # Reutilizar la funcion de reanudacion
        # desarrollada en el Bloque 32.

        resolver(
            self.app,
            config,
            aprobar=aprobar
        )

        snapshot_final = self.app.get_state(
            config
        )

        if (
            snapshot_final.next
            or snapshot_final.interrupts
        ):

            raise RuntimeError(
                "La supervision no ha finalizado."
            )

        resultado = deepcopy(
            snapshot_final.values["resultado"]
        )

        resultado["supervision"][
            "thread_id"
        ] = thread_id

        evento = (
            "revision_rag_aprobada"
            if aprobar
            else "revision_rag_rechazada"
        )

        registrar_supervision(
            resultado,
            evento,
            thread_id
        )

        return resultado
