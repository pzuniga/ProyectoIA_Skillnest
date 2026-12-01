
"""
Logging estructurado y trazabilidad del Copiloto HCP.

Unidad: U2.7 - Observabilidad, seguridad y gobernanza técnica.
Bloque: 31 - Logging estructurado y mitigación de inyección de prompt.

Proyecto: Copiloto de Huella de Carbono de Producto (HCP).
Fuente normativa: NCh-ISO 14067:2019.

Adaptación del código original de la profesora de SkillNest.
"""


# ============================================================
# 1. IMPORTACIONES
# ============================================================

import contextvars
import hashlib
import json
import logging
import sys
import uuid

from logging.handlers import RotatingFileHandler
from pathlib import Path

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import (
    RunnableLambda,
    RunnablePassthrough
)
from langchain_google_genai import ChatGoogleGenerativeAI

from dotenv import load_dotenv

from .consulta_rag_proyecto import cargar_indice
from .registro_rag_proyecto import formatear_contexto


from .prevencion_prompt_inyection_proyecto import (
    PROMPT_SYSTEM,
    PLANTILLA_USUARIO,
    detectar_inyeccion,
    IntentoDeInyeccionError
)

# ============================================================
# 2. CONFIGURACIÓN DEL PROYECTO
# ============================================================

# Identificar la carpeta raíz del proyecto.

RAIZ = Path(__file__).resolve().parents[1]

# Archivo de salida del logging estructurado.

ARCHIVO_LOG = RAIZ / "rag_logs_proyecto.jsonl"

# Base vectorial de la NCh-ISO 14067:2019.

CARPETA_DB = RAIZ / "vectorstore_iso14067_cs600_ov90"

# Modelo de lenguaje utilizado por el proyecto.

MODELO = "gemini-3.5-flash-lite"

# Cantidad de chunks recuperados.

K = 3

# Cargar las variables de entorno.

load_dotenv(RAIZ / ".env")


# ============================================================
# 3. IDENTIFICADOR DE TRAZABILIDAD
# ============================================================

# ContextVar permite mantener el identificador de una consulta
# aislado dentro de su contexto de ejecución.

trace_id_var = contextvars.ContextVar(
    "trace_id",
    default=None
)


# ============================================================
# 4. FORMATO JSON DE LOS REGISTROS
# ============================================================

class JsonFormatter(logging.Formatter):
    """
    Transforma cada evento de logging en un objeto JSON
    de una sola línea.
    """

    def format(self, record):

        payload = {
            "ts": self.formatTime(
                record,
                "%Y-%m-%dT%H:%M:%S"
            ),
            "level": record.levelname,
            "msg": record.getMessage(),
            "trace_id": trace_id_var.get()
        }

        # Incorporar información adicional del evento.

        if hasattr(record, "extra_data"):
            payload.update(record.extra_data)

        return json.dumps(
            payload,
            ensure_ascii=False
        )


# ============================================================
# 5. CONFIGURACIÓN DEL LOGGER
# ============================================================

logger = logging.getLogger("rag_pipeline_proyecto")

logger.setLevel(logging.INFO)


# ------------------------------------------------------------
# 5.1. Handler de consola
# ------------------------------------------------------------

handler = logging.StreamHandler(sys.stdout)

handler.setFormatter(JsonFormatter())


# ------------------------------------------------------------
# 5.2. Handler de archivo JSONL
# ------------------------------------------------------------

archivo_handler = RotatingFileHandler(
    ARCHIVO_LOG,
    maxBytes=5 * 1024 * 1024,
    backupCount=3,
    encoding="utf-8"
)

archivo_handler.setFormatter(JsonFormatter())


# ------------------------------------------------------------
# 5.3. Asociación de handlers
# ------------------------------------------------------------

logger.handlers = [
    handler,
    archivo_handler
]

# Evitar la duplicación de registros por propagación.

logger.propagate = False


# ============================================================
# 6. GENERACIÓN DE HUELLAS DIGITALES
# ============================================================

def generar_huella(texto: str) -> str:
    """
    Genera una huella SHA-256 truncada a 12 caracteres.

    Permite identificar consultas, documentos, respuestas
    y versiones de prompts sin guardar su texto original.
    """

    return hashlib.sha256(
        texto.encode("utf-8")
    ).hexdigest()[:12]


# ============================================================
# REGISTRO DE CONSUMO DEL MODELO DE LENGUAJE
# ============================================================

def registrar_consumo(respuesta):
    """
    Registra el consumo de tokens informado por el modelo.

    Utiliza los metadatos reales de la respuesta, siguiendo
    la actividad práctica de la lección 60 de SkillNest.
    """

    uso = getattr(respuesta, "usage_metadata", None) or {}

    logger.info(
        "consumo registrado",
        extra={
            "extra_data": {
                "evento": "consumo_llm",
                "input_tokens": uso.get("input_tokens"),
                "output_tokens": uso.get("output_tokens"),
                "total_tokens": uso.get("total_tokens")
            }
        }
    )


# ============================================================
# 7. HANDLER DE TRAZABILIDAD
# ============================================================

class HandlerDeTrazabilidad(BaseCallbackHandler):
    """
    Captura los eventos internos de LangChain durante
    la ejecución del RAG del Copiloto HCP.
    """

    # --------------------------------------------------------
    # 7.1. Inicio de la cadena
    # --------------------------------------------------------

    def on_chain_start(
        self,
        serialized,
        inputs,
        *,
        run_id,
        parent_run_id=None,
        **kwargs
    ):

        # Registrar solamente el inicio de la cadena principal.

        if parent_run_id is None:

            logger.info(
                "inicio_cadena",
                extra={
                    "extra_data": {
                        "root_run_id": str(run_id)
                    }
                }
            )


    # --------------------------------------------------------
    # 7.2. Inicio de la recuperación documental
    # --------------------------------------------------------

    def on_retriever_start(
        self,
        serialized,
        query,
        *,
        run_id,
        parent_run_id=None,
        metadata=None,
        **kwargs
    ):

        logger.info(
            "retriever_start",
            extra={
                "extra_data": {
                    "run_id": str(run_id),

                    "parent_run_id": (
                        str(parent_run_id)
                        if parent_run_id is not None
                        else None
                    ),

                    "query_len": len(query),

                    "query_hash": generar_huella(query),

                    "meta_trace": (
                        metadata or {}
                    ).get("trace_id")
                }
            }
        )


    # --------------------------------------------------------
    # 7.3. Término de la recuperación documental
    # --------------------------------------------------------

    def on_retriever_end(
        self,
        documents,
        *,
        run_id,
        parent_run_id=None,
        **kwargs
    ):

        # Generar una huella digital para cada chunk.

        docs_huellas = [
            generar_huella(doc.page_content)
            for doc in documents
        ]

        # Identificar los documentos recuperados.

        ids_documentos = [
            getattr(doc, "id", None)
            or doc.metadata.get("unidad_id")
            for doc in documents
        ]

        # Identificar los apartados normativos recuperados.

        apartados = [
            doc.metadata.get("apartado_fila")
            or doc.metadata.get("apartado")
            for doc in documents
        ]

        logger.info(
            "retriever_end",
            extra={
                "extra_data": {
                    "run_id": str(run_id),

                    "parent_run_id": (
                        str(parent_run_id)
                        if parent_run_id is not None
                        else None
                    ),

                    "n_documents": len(documents),

                    "huellas_docs": docs_huellas,

                    "ids_documentos": ids_documentos,

                    "apartados": apartados
                }
            }
        )


    # --------------------------------------------------------
    # 7.4. Inicio del modelo de lenguaje
    # --------------------------------------------------------

    def on_chat_model_start(
        self,
        serialized,
        messages,
        *,
        run_id,
        parent_run_id=None,
        **kwargs
    ):

        logger.info(
            "llm_start",
            extra={
                "extra_data": {
                    "run_id": str(run_id),

                    "parent_run_id": (
                        str(parent_run_id)
                        if parent_run_id is not None
                        else None
                    ),

                    "n_prompts": len(messages)
                }
            }
        )



    # --------------------------------------------------------
    # 7.5. Término de la generación de la respuesta
    # --------------------------------------------------------

    def on_llm_end(
        self,
        response,
        *,
        run_id,
        parent_run_id=None,
        **kwargs
    ):

        # Extraer la respuesta generada por el modelo.

        generacion = response.generations[0][0]

        texto_salida = generacion.text

        logger.info(
            "llm_end",
            extra={
                "extra_data": {
                    "run_id": str(run_id),

                    "parent_run_id": (
                        str(parent_run_id)
                        if parent_run_id is not None
                        else None
                    ),

                    "chars_respuesta": len(texto_salida),

                    "respuesta_hash": generar_huella(
                        texto_salida
                    )
                }
            }
        )

        # Registrar el consumo de tokens informado por el modelo.
        # Actividad práctica de SkillNest - Lección 60.

        mensaje = getattr(generacion, "message", None)

        registrar_consumo(mensaje)




# ============================================================
# FILTRADO DE DOCUMENTOS RECUPERADOS
# ============================================================

def filtrar_documentos(documentos):

    # Separar documentos aceptados y descartados.

    seguros, descartados = [], []

    for doc in documentos:

        patrones = detectar_inyeccion(
            doc.page_content
        )

        if patrones:

            descartados.append(
                (doc, patrones)
            )

            logger.warning(
                "inyeccion_indirecta_detectada",
                extra={
                    "extra_data": {
                        "documento_hash": generar_huella(
                            doc.page_content
                        ),
                        "documento_id": (
                            getattr(doc, "id", None)
                            or doc.metadata.get("unidad_id")
                        ),
                        "apartado": (
                            doc.metadata.get("apartado_fila")
                            or doc.metadata.get("apartado")
                        ),
                        "n_patrones": len(patrones)
                    }
                }
            )

        else:

            seguros.append(doc)

    return seguros, descartados


# ============================================================
# FORMATEO SEGURO DEL CONTEXTO
# ============================================================

def formatear_contexto_seguro(documentos):

    # Aplicar el filtro de inyeccion indirecta.

    seguros, descartados = filtrar_documentos(
        documentos
    )

    # Registrar el resultado del filtrado.

    logger.info(
        "filtrado_documentos",
        extra={
            "extra_data": {
                "n_recuperados": len(documentos),
                "n_aceptados": len(seguros),
                "n_descartados": len(descartados)
            }
        }
    )

    # Si no quedan documentos aceptados,
    # detener el flujo antes de invocar el LLM.

    if not seguros:

        logger.warning(
            "contexto_vacio_bloqueado",
            extra={
                "extra_data": {
                    "n_recuperados": len(documentos),
                    "n_descartados": len(descartados)
                }
            }
        )

        raise ValueError(
            "No existen documentos aceptados para construir "
            "el contexto. No se invocara el modelo."
        )

    # Reutilizar el formateo normativo del proyecto.

    contexto, citas = formatear_contexto(seguros)

    # Registrar las referencias que realmente seran
    # incorporadas al prompt.

    logger.info(
        "contexto_validado",
        extra={
            "extra_data": {
                "n_documentos": len(seguros),
                "contexto_hash": generar_huella(contexto),
                "citas_disponibles": citas
            }
        }
    )

    return contexto



# ============================================================
# 8. EJECUCIÓN DE LA CONSULTA RAG
# ============================================================

def ejecutar_consulta(
    vectorstore,
    pregunta: str,
    k: int = 3
):

    # Generar un identificador único para la consulta.

    token = trace_id_var.set(
        f"trace-{uuid.uuid4().hex[:8]}"
    )

    try:

        # ----------------------------------------------------
        # 8.1. Validación de inyección directa
        # ----------------------------------------------------

        patrones_pregunta = detectar_inyeccion(pregunta)

        if patrones_pregunta:

            logger.warning(
                "inyeccion_directa_bloqueada",
                extra={
                    "extra_data": {
                        "query_len": len(pregunta),
                        "query_hash": generar_huella(pregunta),
                        "n_patrones": len(patrones_pregunta)
                    }
                }
            )

            raise IntentoDeInyeccionError(
                f"Consulta bloqueada por seguridad. "
                f"Patrones detectados: {len(patrones_pregunta)}"
            )


        # ----------------------------------------------------
        # 8.2. Recuperador documental
        # ----------------------------------------------------

        retriever = vectorstore.as_retriever(
            search_kwargs={"k": k}
        )


        # ----------------------------------------------------
        # 8.3. Definición del prompt
        # ----------------------------------------------------

        prompt = ChatPromptTemplate.from_messages([

            ("system", PROMPT_SYSTEM),

            ("human", PLANTILLA_USUARIO)

        ])


        # ----------------------------------------------------
        # 8.4. Modelo de lenguaje
        # ----------------------------------------------------

        modelo = ChatGoogleGenerativeAI(
            model=MODELO
        )


        # ----------------------------------------------------
        # 8.5. Formateo seguro del contexto recuperado
        # ----------------------------------------------------

        runnable_contexto = RunnableLambda(
            formatear_contexto_seguro
        )


        # ----------------------------------------------------
        # 8.6. Construcción de la cadena RAG
        # ----------------------------------------------------

        cadena = (
            {
                "contexto": retriever | runnable_contexto,
                "pregunta": RunnablePassthrough()
            }
            | prompt
            | modelo
            | StrOutputParser()
        )


        # ----------------------------------------------------
        # 8.7. Handler de trazabilidad
        # ----------------------------------------------------

        handler = HandlerDeTrazabilidad()


        # ----------------------------------------------------
        # 8.8. Ejecución de la cadena
        # ----------------------------------------------------

        respuesta = cadena.invoke(
            pregunta,
            config={
                "callbacks": [handler],
                "metadata": {
                    "trace_id": trace_id_var.get()
                }
            }
        )

        return respuesta


    finally:

        # Restablecer el contexto de trazabilidad.

        trace_id_var.reset(token)



# ============================================================
# 9. PRUEBA DEL FLUJO COMPLETO SIMULADO
# ============================================================

def probar_trazabilidad():
    """
    Simula los cinco callbacks sin utilizar Chroma ni Gemini.

    Permite comprobar el funcionamiento del logging,
    la generación de huellas y la relación entre eventos.
    """

    from langchain_core.documents import Document

    from langchain_core.messages import (
        SystemMessage,
        HumanMessage,
        AIMessage
    )

    from langchain_core.outputs import (
        LLMResult,
        ChatGeneration
    )


    # --------------------------------------------------------
    # 9.1. Generación del Trace ID
    # --------------------------------------------------------

    token = trace_id_var.set(
        f"trace-{uuid.uuid4().hex[:8]}"
    )

    try:

        handler = HandlerDeTrazabilidad()

        root_run_id = uuid.uuid4()
        retriever_run_id = uuid.uuid4()
        llm_run_id = uuid.uuid4()

        pregunta = (
            "Que establece la ISO 14067 "
            "sobre la unidad funcional?"
        )


        # ----------------------------------------------------
        # EVENTO 1: Inicio de la cadena
        # ----------------------------------------------------

        handler.on_chain_start(
            None,
            {"pregunta": pregunta},
            run_id=root_run_id
        )


        # ----------------------------------------------------
        # EVENTO 2: Inicio de recuperación
        # ----------------------------------------------------

        handler.on_retriever_start(
            None,
            pregunta,
            run_id=retriever_run_id,
            parent_run_id=root_run_id,
            metadata={
                "trace_id": trace_id_var.get()
            }
        )


        # ----------------------------------------------------
        # EVENTO 3: Documentos recuperados
        # ----------------------------------------------------

        # Documentos ficticios utilizados para las pruebas.
        # No corresponden a textos de la norma.

        documentos = [

            Document(
                page_content="Fragmento documental simulado A",
                metadata={
                    "unidad_id": "U001",
                    "apartado": "PRUEBA-A"
                }
            ),

            Document(
                page_content="Fragmento documental simulado B",
                metadata={
                    "unidad_id": "U002",
                    "apartado": "PRUEBA-B"
                }
            )

        ]

        handler.on_retriever_end(
            documentos,
            run_id=retriever_run_id,
            parent_run_id=root_run_id
        )


        # ----------------------------------------------------
        # EVENTO 4: Inicio del modelo de lenguaje
        # ----------------------------------------------------

        mensajes = [[

            SystemMessage(
                content="Eres un asistente especializado en HCP"
            ),

            HumanMessage(
                content=pregunta
            )

        ]]

        handler.on_chat_model_start(
            None,
            mensajes,
            run_id=llm_run_id,
            parent_run_id=root_run_id
        )


        # ----------------------------------------------------
        # EVENTO 5: Respuesta generada
        # ----------------------------------------------------

        respuesta = LLMResult(
            generations=[[
                ChatGeneration(
                    message=AIMessage(
                        content="Respuesta simulada del Copiloto HCP"
                    )
                )
            ]]
        )

        handler.on_llm_end(
            respuesta,
            run_id=llm_run_id,
            parent_run_id=root_run_id
        )


    finally:

        trace_id_var.reset(token)


    print("\nPrueba de trazabilidad finalizada.")

    print(
        "Trace ID restablecido:",
        trace_id_var.get()
    )


# ============================================================
# 10. EJECUCIÓN DEL PROGRAMA
# ============================================================


# ============================================================
# 10. EJECUCIÓN DEL PROGRAMA
# ============================================================

if __name__ == "__main__":

    # Cargar la base vectorial del proyecto.

    vs = cargar_indice(CARPETA_DB)

    # Definir una consulta normativa.

    pregunta = (
        "¿En qué condiciones se pueden utilizar datos "
        "secundarios en un estudio de huella de carbono "
        "de producto?"
    )

    # Ejecutar el RAG con logging y trazabilidad.

    respuesta = ejecutar_consulta(
        vs,
        pregunta,
        K
    )

    # Mostrar la respuesta generada.

    print("\n--- RESPUESTA DEL COPILOTO HCP ---\n")

    print(respuesta)
