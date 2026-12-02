
"""
Servicio RAG integrado del Copiloto HCP.

Unidad U2.8 - Gate 2.
Integracion y orquestacion.

Version de desarrollo: 0.1.0

Integra recuperacion semantica, seguridad, citacion,
latencia, costo y logging estructurado.

Las respuestas generadas tienen caracter de borrador.
La supervision humana se incorporara en la siguiente
etapa de integracion.
"""


# ============================================================
# 1. IMPORTACIONES
# ============================================================

import re
import time
import uuid

from pathlib import Path
from typing import Any

from langchain_core.prompts import ChatPromptTemplate

from .consulta_rag_proyecto import (
    cargar_indice,
    VECTORSTORE_DEFAULT
)

from .registro_rag_proyecto import (
    medir,
    calcular_costo,
    formatear_contexto,
    MODELO_DEFAULT,
    EMBEDDINGS_MODELO
)

from .logs_rag_proyecto import (
    logger,
    trace_id_var,
    generar_huella,
    filtrar_documentos,
    HandlerDeTrazabilidad
)

from .prevencion_prompt_inyection_proyecto import (
    detectar_inyeccion,
    PLANTILLA_USUARIO
)

from .registro_prompts_proyecto import (
    PROMPT_SYSTEM_V2,
    huella_prompt
)


# ============================================================
# 2. CONFIGURACION DEL SERVICIO
# ============================================================

VERSION_SERVICIO = "0.1.0"

VERSION_PROMPT = "v2"

K_DEFAULT = 3


# ============================================================
# 3. VALIDACION DE CITAS
# ============================================================

def validar_citas(
    respuesta: str,
    citas_disponibles: dict
) -> dict:

    # Identificar referencias numericas individuales
    # y agrupadas, por ejemplo:
    # [1], [2], [1, 2] y [1, 2, 3].

    grupos = re.findall(
        r"\[\s*(\d+(?:\s*,\s*\d+)*)\s*\]",
        respuesta
    )

    # Separar los numeros de cada grupo.

    numeros = []

    for grupo in grupos:

        for numero in grupo.split(","):

            numeros.append(
                numero.strip()
            )

    # Eliminar referencias repetidas,
    # conservando su orden de aparicion.

    numeros = list(
        dict.fromkeys(numeros)
    )

    # Identificar referencias existentes.

    validas = [
        numero for numero in numeros
        if numero in citas_disponibles
    ]

    # Identificar referencias inexistentes.

    invalidas = [
        numero for numero in numeros
        if numero not in citas_disponibles
    ]

    # La respuesta cumple cuando contiene
    # al menos una referencia valida
    # y ninguna referencia inexistente.

    return {
        "cumple": bool(validas) and not invalidas,
        "citas_detectadas": numeros,
        "citas_invalidas": invalidas,
        "fuentes": [
            citas_disponibles[numero]
            for numero in validas
        ]
    }



# ============================================================
# 4. ESTRUCTURA DE RESPUESTA
# ============================================================

def crear_resultado(trace_id: str, k: int | None) -> dict:

    return {
        "estado": None,
        "trace_id": trace_id,
        "version_servicio": VERSION_SERVICIO,
        "respuesta": None,
        "fuentes": [],
        "recuperacion": {
            "k": k,
            "chunks_recuperados": 0,
            "chunks_aceptados": 0,
            "chunks_descartados": 0
        },
        "metricas": {
            "tiempos_ms": {},
            "tiempo_total_ms": None,
            "tokens_entrada": None,
            "tokens_salida": None,
            "tokens_totales": None,
            "costo_estimado_usd": None
        },
        "versionado": {
            "modelo_generacion": MODELO_DEFAULT,
            "modelo_embeddings": EMBEDDINGS_MODELO,
            "prompt_version": VERSION_PROMPT,
            "prompt_huella": huella_prompt(
                PROMPT_SYSTEM_V2
            ),
            "plantilla_usuario_huella": huella_prompt(
                PLANTILLA_USUARIO
            )
        },
        "validacion_citas": None,
        "supervision": {
            "estado_aprobacion": "no_integrada"
        },
        "error": None
    }


# ============================================================
# 5. EXTRACCION DEL TEXTO GENERADO
# ============================================================

def extraer_texto(respuesta: Any) -> str:

    contenido = getattr(
        respuesta,
        "content",
        ""
    )

    if isinstance(contenido, str):

        return contenido

    if isinstance(contenido, list):

        return "\n".join(
            elemento
            if isinstance(elemento, str)
            else elemento.get("text", "")
            for elemento in contenido
            if isinstance(elemento, (str, dict))
        )

    return ""


# ============================================================
# 6. SERVICIO RAG INTEGRADO
# ============================================================

def ejecutar_servicio_rag(
    vectorstore,
    pregunta: str,
    k: int = K_DEFAULT,
    chat_model=None,
    permiso_api: bool = False
) -> dict:

    trace_id = f"trace-{uuid.uuid4().hex}"

    token = trace_id_var.set(trace_id)

    inicio = time.perf_counter()

    tiempos = {}

    resultado = crear_resultado(
        trace_id,
        k if type(k) is int and k >= 1 else None
    )

    try:

        # ----------------------------------------------------
        # 6.1. VALIDACION DE ENTRADA
        # ----------------------------------------------------

        if (
            not isinstance(pregunta, str)
            or not pregunta.strip()
            or type(k) is not int
            or k < 1
        ):

            resultado["estado"] = "entrada_invalida"

            resultado["error"] = (
                "Pregunta o parametro k invalido."
            )

            return resultado

        pregunta = pregunta.strip()

        logger.info(
            "inicio_servicio_rag",
            extra={
                "extra_data": {
                    "query_len": len(pregunta),
                    "query_hash": generar_huella(pregunta),
                    "k": k
                }
            }
        )

        # ----------------------------------------------------
        # 6.2. DETECCION DE INYECCION DIRECTA
        # ----------------------------------------------------

        patrones = detectar_inyeccion(pregunta)

        if patrones:

            resultado["estado"] = "bloqueado_seguridad"

            resultado["error"] = (
                "Consulta bloqueada por seguridad."
            )

            return resultado

        # ----------------------------------------------------
        # 6.3. AUTORIZACION DE USO DE API
        # ----------------------------------------------------

        if permiso_api is not True:

            resultado["estado"] = "sin_autorizacion"

            resultado["error"] = (
                "No existe autorizacion para utilizar la API."
            )

            return resultado

        # ----------------------------------------------------
        # 6.4. CONFIGURACION DE CALLBACKS
        # ----------------------------------------------------

        config = {
            "callbacks": [
                HandlerDeTrazabilidad()
            ],
            "metadata": {
                "trace_id": trace_id
            }
        }

        # ----------------------------------------------------
        # 6.5. RECUPERACION SEMANTICA
        # ----------------------------------------------------

        with medir(tiempos, "embed_y_busqueda"):

            retriever = vectorstore.as_retriever(
                search_kwargs={"k": k}
            )

            documentos = retriever.invoke(
                pregunta,
                config=config
            )

        resultado["recuperacion"][
            "chunks_recuperados"
        ] = len(documentos)

        # ----------------------------------------------------
        # 6.6. FILTRADO DOCUMENTAL
        # ----------------------------------------------------

        with medir(tiempos, "filtrado_documental"):

            seguros, descartados = filtrar_documentos(
                documentos
            )

        resultado["recuperacion"][
            "chunks_aceptados"
        ] = len(seguros)

        resultado["recuperacion"][
            "chunks_descartados"
        ] = len(descartados)

        if not seguros:

            resultado["estado"] = "contexto_insuficiente"

            resultado["respuesta"] = (
                "No se dispone de contexto documental "
                "aceptado para responder la consulta."
            )

            return resultado

        # ----------------------------------------------------
        # 6.7. CONSTRUCCION DEL PROMPT
        # ----------------------------------------------------

        with medir(tiempos, "armado_prompt"):

            contexto, citas = formatear_contexto(
                seguros
            )

            plantilla = ChatPromptTemplate.from_messages([
                ("system", PROMPT_SYSTEM_V2),
                ("human", PLANTILLA_USUARIO)
            ])

            mensajes = plantilla.format_messages(
                contexto=contexto,
                pregunta=pregunta
            )

        # ----------------------------------------------------
        # 6.8. INICIALIZACION DEL MODELO
        # ----------------------------------------------------

        if chat_model is None:

            from langchain_google_genai import (
                ChatGoogleGenerativeAI
            )

            chat_model = ChatGoogleGenerativeAI(
                model=MODELO_DEFAULT
            )

        # ----------------------------------------------------
        # 6.9. GENERACION DE LA RESPUESTA
        # ----------------------------------------------------

        with medir(tiempos, "generacion"):

            respuesta_modelo = chat_model.invoke(
                mensajes,
                config=config
            )

        respuesta = extraer_texto(
            respuesta_modelo
        ).strip()

        # ----------------------------------------------------
        # 6.10. REGISTRO DE TOKENS Y COSTO
        # ----------------------------------------------------

        uso = getattr(
            respuesta_modelo,
            "usage_metadata",
            None
        ) or {}

        entrada = uso.get("input_tokens")

        salida = uso.get("output_tokens")

        resultado["metricas"].update({
            "tokens_entrada": entrada,
            "tokens_salida": salida,
            "tokens_totales": uso.get("total_tokens")
        })

        if (
            type(entrada) is int
            and type(salida) is int
            and entrada >= 0
            and salida >= 0
        ):

            resultado["metricas"][
                "costo_estimado_usd"
            ] = calcular_costo(
                entrada,
                salida
            )

        # ----------------------------------------------------
        # 6.11. VALIDACION DE CITAS
        # ----------------------------------------------------

        with medir(tiempos, "validacion_citas"):

            evaluacion = validar_citas(
                respuesta,
                citas
            )

        resultado["validacion_citas"] = {
            "cumple": evaluacion["cumple"],
            "citas_detectadas": evaluacion["citas_detectadas"],
            "citas_invalidas": evaluacion["citas_invalidas"]
        }

        if not evaluacion["cumple"]:

            resultado["estado"] = "citas_invalidas"

            resultado["error"] = (
                "La respuesta no contiene referencias "
                "validas o contiene referencias inexistentes."
            )

            return resultado

        # ----------------------------------------------------
        # 6.12. RESPUESTA ESTRUCTURADA
        # ----------------------------------------------------

        resultado["estado"] = "borrador"

        resultado["respuesta"] = respuesta

        resultado["fuentes"] = evaluacion["fuentes"]

        return resultado

    # --------------------------------------------------------
    # 6.13. MANEJO CONTROLADO DE ERRORES
    # --------------------------------------------------------

    except Exception as exc:

        resultado["estado"] = "error"

        resultado["respuesta"] = None

        resultado["error"] = (
            f"Error durante la ejecucion: "
            f"{type(exc).__name__}"
        )

        logger.error(
            "error_servicio_rag",
            extra={
                "extra_data": {
                    "tipo_error": type(exc).__name__
                }
            }
        )

        return resultado

    # --------------------------------------------------------
    # 6.14. CIERRE DE TRAZABILIDAD Y METRICAS
    # --------------------------------------------------------

    finally:

        try:

            resultado["metricas"]["tiempos_ms"] = {
                etapa: round(segundos * 1000, 2)
                for etapa, segundos in tiempos.items()
            }

            resultado["metricas"]["tiempo_total_ms"] = round(
                (time.perf_counter() - inicio) * 1000,
                2
            )

            logger.info(
                "fin_servicio_rag",
                extra={
                    "extra_data": {
                        "estado": resultado["estado"],
                        "recuperacion": resultado["recuperacion"],
                        "metricas": resultado["metricas"],
                        "versionado": resultado["versionado"]
                    }
                }
            )

        finally:

            trace_id_var.reset(token)


# ============================================================
# 7. CARGA DEL INDICE DEL PROYECTO
# ============================================================

def inicializar_indice(
    ruta: Path = VECTORSTORE_DEFAULT
):

    return cargar_indice(
        Path(ruta)
    )
