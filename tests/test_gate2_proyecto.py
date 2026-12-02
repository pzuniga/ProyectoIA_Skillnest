
"""
Verificacion de evidencias del Gate 2.

Proyecto: Copiloto HCP.
Unidad U2.8 - Integracion y orquestacion.

Primera etapa:
- Consolidacion de escenarios funcionales.
- Verificacion referencial de citas.
- Revision estructural de evidencias.
- Supervision humana efectiva.
- Correlacion de eventos mediante Trace ID.

No consume la API de Gemini.
No modifica el indice vectorial.
No acredita por si sola todos los criterios
no compensables del Gate 2.
"""


# ============================================================
# 1. IMPORTACIONES
# ============================================================

import json

from pathlib import Path

import pytest


# ============================================================
# 2. CONFIGURACION
# ============================================================

RAIZ = Path(__file__).resolve().parents[1]

ARCHIVO_EVIDENCIA = (
    RAIZ
    / "docs"
    / "evidencias"
    / "Gate2"
    / "ensayo_funcional_gate2.jsonl"
)

ARCHIVO_LOG = (
    RAIZ / "rag_logs_proyecto.jsonl"
)

ESTADOS_ESPERADOS = {
    "EF01": "ok",
    "EF02": "ok",
    "EF03": "rechazado",
    "EF04": "bloqueado_seguridad",
    "EF05": "entrada_invalida",
    "EF06": "sin_autorizacion"
}

CASOS_API = [
    "EF01",
    "EF02",
    "EF03"
]

CASOS_SIN_API = [
    "EF04",
    "EF05",
    "EF06"
]


# ============================================================
# 3. LECTURA DE ARCHIVOS JSONL
# ============================================================

def leer_jsonl(ruta):

    assert ruta.is_file(), (
        f"No existe el archivo requerido: {ruta.name}"
    )

    registros = []

    with ruta.open(
        "r",
        encoding="utf-8-sig"
    ) as archivo:

        for numero, linea in enumerate(
            archivo,
            start=1
        ):

            if not linea.strip():

                continue

            try:

                registro = json.loads(linea)

            except json.JSONDecodeError:

                pytest.fail(
                    f"JSON invalido en {ruta.name}, "
                    f"linea {numero}"
                )

            assert isinstance(registro, dict)

            registros.append(registro)

    assert registros, (
        f"Archivo sin registros: {ruta.name}"
    )

    return registros


# ============================================================
# 4. EVIDENCIAS DEL ENSAYO
# ============================================================

@pytest.fixture(scope="module")
def evidencias():

    registros = leer_jsonl(
        ARCHIVO_EVIDENCIA
    )

    # Utilizar la ultima ejecucion de cada caso.
    # Las ejecuciones anteriores permanecen en el JSONL.

    return {
        registro["caso"]: registro
        for registro in registros
    }


@pytest.fixture(scope="module")
def eventos():

    # Incluir respaldos generados por el logger rotativo.

    rutas = [
        ARCHIVO_LOG
    ]

    rutas.extend(
        ruta
        for ruta in RAIZ.glob(
            "rag_logs_proyecto.jsonl.*"
        )
        if ruta.is_file()
        and ruta.suffix[1:].isdigit()
    )

    registros = []

    for ruta in rutas:

        if ruta.is_file() and ruta.stat().st_size:

            registros.extend(
                leer_jsonl(ruta)
            )

    assert registros, (
        "No existen registros operacionales."
    )

    return registros


# ============================================================
# 5. NC01 - EVIDENCIA FUNCIONAL PARCIAL
# ============================================================

@pytest.mark.parametrize(
    "caso",
    list(ESTADOS_ESPERADOS)
)
def test_nc01_estado_escenario(
    evidencias,
    caso
):

    assert caso in evidencias

    registro = evidencias[caso]

    assert (
        registro["estado_final"]
        == ESTADOS_ESPERADOS[caso]
    )

    assert registro["cumple_escenario"] is True

    assert registro["controles_correctos"] is True

    assert registro["trace_consistente"] is True


@pytest.mark.parametrize(
    "caso",
    CASOS_API
)
def test_nc01_recuperacion_y_generacion(
    evidencias,
    caso
):

    registro = evidencias[caso]

    recuperacion = registro["recuperacion"]

    metricas = registro["metricas"]

    assert recuperacion["chunks_recuperados"] > 0

    assert recuperacion["chunks_aceptados"] > 0

    assert (
        recuperacion["chunks_recuperados"]
        ==
        recuperacion["chunks_aceptados"]
        + recuperacion["chunks_descartados"]
    )

    for etapa in [
        "embed_y_busqueda",
        "armado_prompt",
        "generacion"
    ]:

        assert (
            etapa
            in metricas["tiempos_ms"]
        )

        assert metricas["tiempos_ms"][etapa] >= 0

    assert metricas["tiempo_total_ms"] > 0


@pytest.mark.parametrize(
    "caso",
    CASOS_SIN_API
)
def test_nc01_bloqueo_antes_de_api(
    evidencias,
    caso
):

    registro = evidencias[caso]

    metricas = registro["metricas"]

    assert (
        registro["recuperacion"]["chunks_recuperados"]
        == 0
    )

    assert (
        "embed_y_busqueda"
        not in metricas["tiempos_ms"]
    )

    assert (
        "generacion"
        not in metricas["tiempos_ms"]
    )

    assert metricas["tokens_entrada"] is None

    assert metricas["tokens_salida"] is None

    assert metricas["costo_estimado_usd"] is None


# ============================================================
# 6. NC02 - VALIDACION REFERENCIAL
# ============================================================

@pytest.mark.parametrize(
    "caso",
    CASOS_API
)
def test_nc02_citas_referenciales(
    evidencias,
    caso
):

    validacion = evidencias[caso][
        "validacion_citas"
    ]

    assert validacion is not None

    assert validacion["cumple"] is True

    assert validacion["citas_detectadas"]

    assert validacion["citas_invalidas"] == []


# ============================================================
# 7. NC03 - MINIMIZACION ESTRUCTURAL
# ============================================================

CAMPOS_NO_PERMITIDOS = {
    "pregunta",
    "query",
    "respuesta",
    "respuesta_generada",
    "page_content",
    "contexto",
    "prompt",
    "mensajes",
    "messages",
    "api_key",
    "gemini_api_key",
    "password",
    "authorization"
}


def buscar_campos_no_permitidos(objeto):

    encontrados = []

    if isinstance(objeto, dict):

        for clave, valor in objeto.items():

            if clave.lower() in CAMPOS_NO_PERMITIDOS:

                encontrados.append(clave)

            encontrados.extend(
                buscar_campos_no_permitidos(valor)
            )

    elif isinstance(objeto, list):

        for elemento in objeto:

            encontrados.extend(
                buscar_campos_no_permitidos(elemento)
            )

    return encontrados


def test_nc03_evidencias_minimizadas(
    evidencias
):

    for caso, registro in evidencias.items():

        campos = buscar_campos_no_permitidos(
            registro
        )

        assert not campos, (
            f"Campos no permitidos en {caso}: "
            f"{campos}"
        )


def test_nc03_logs_del_ensayo_minimizados(
    evidencias,
    eventos
):

    traces = {
        registro["trace_id"]
        for registro in evidencias.values()
    }

    eventos_ensayo = [
        evento
        for evento in eventos
        if evento.get("trace_id") in traces
    ]

    assert eventos_ensayo

    for evento in eventos_ensayo:

        campos = buscar_campos_no_permitidos(
            evento
        )

        assert not campos, (
            "Se detectaron campos no permitidos "
            "en los registros del ensayo."
        )


# ============================================================
# 8. NC04 - SUPERVISION HUMANA
# ============================================================

@pytest.mark.parametrize(
    "caso",
    CASOS_API
)
def test_nc04_interrupcion_y_retencion(
    evidencias,
    caso
):

    registro = evidencias[caso]

    assert (
        registro["estado_inicial"]
        == "pendiente_aprobacion"
    )

    assert (
        registro["interrupcion_verificada"]
        is True
    )

    assert (
        registro["respuesta_retenida_antes_revision"]
        is True
    )

    assert registro["thread_id"]

    assert registro["trace_id"]

    assert registro["trace_consistente"] is True


@pytest.mark.parametrize(
    "caso",
    ["EF01", "EF02"]
)
def test_nc04_aprobacion_efectiva(
    evidencias,
    caso
):

    registro = evidencias[caso]

    assert registro["decision_humana"] is True

    assert registro["estado_final"] == "ok"

    assert registro["respuesta_liberada"] is True

    assert (
        registro["supervision"]["estado_aprobacion"]
        == "aprobado"
    )


def test_nc04_rechazo_efectivo(
    evidencias
):

    registro = evidencias["EF03"]

    assert registro["decision_humana"] is False

    assert registro["estado_final"] == "rechazado"

    assert registro["respuesta_liberada"] is False

    assert (
        registro["supervision"]["estado_aprobacion"]
        == "rechazado"
    )


def test_nc04_hilos_independientes(
    evidencias
):

    registros = [
        evidencias[caso]
        for caso in CASOS_API
    ]

    threads = {
        registro["thread_id"]
        for registro in registros
    }

    traces = {
        registro["trace_id"]
        for registro in registros
    }

    assert len(threads) == len(registros)

    assert len(traces) == len(registros)


# ============================================================
# 9. OBSERVABILIDAD Y TRAZABILIDAD
# ============================================================

@pytest.mark.parametrize(
    "caso",
    CASOS_API
)
def test_trazabilidad_flujo_completo(
    evidencias,
    eventos,
    caso
):

    registro = evidencias[caso]

    trace_id = registro["trace_id"]

    propios = [

        evento
        for evento in eventos
        if evento.get("trace_id") == trace_id

    ]

    mensajes = [
        evento.get("msg")
        for evento in propios
    ]

    esperados = [
        "inicio_servicio_rag",
        "retriever_start",
        "retriever_end",
        "llm_start",
        "llm_end",
        "fin_servicio_rag",
        "revision_rag_pendiente"
    ]

    for esperado in esperados:

        assert mensajes.count(esperado) == 1

    evento_final = (

        "revision_rag_aprobada"

        if registro["decision_humana"]

        else "revision_rag_rechazada"
    )

    assert mensajes.count(evento_final) == 1

    assert mensajes.index("llm_end") < (
        mensajes.index("revision_rag_pendiente")
    )

    assert (
        mensajes.index("revision_rag_pendiente")
        < mensajes.index(evento_final)
    )

    decisiones = [
        evento
        for evento in propios
        if evento.get("msg") == evento_final
    ]

    assert (
        decisiones[0]["thread_id"]
        == registro["thread_id"]
    )

    consumos = [
        evento
        for evento in propios
        if evento.get("evento") == "consumo_llm"
    ]

    assert len(consumos) == 1

    consumo = consumos[0]

    metricas = registro["metricas"]

    assert (
        consumo["input_tokens"]
        == metricas["tokens_entrada"]
    )

    assert (
        consumo["output_tokens"]
        == metricas["tokens_salida"]
    )

    assert (
        consumo["total_tokens"]
        == metricas["tokens_totales"]
    )
