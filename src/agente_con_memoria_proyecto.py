"""Copiloto HCP con herramientas, memoria, aprobación y trazabilidad."""

# 1. BIBLIOTECAS

# Carga variables de configuración y credenciales desde .env.
from dotenv import load_dotenv

# Conecta LangChain con Gemini.
from langchain_google_genai import ChatGoogleGenerativeAI

# Convierte funciones en herramientas para el agente.
from langchain_core.tools import tool

# Construyen los mensajes y los espacios para historial.
from langchain_core.prompts import (
    ChatPromptTemplate,
    MessagesPlaceholder,
)

# Incorpora una función como paso de una cadena.
from langchain_core.runnables import RunnableLambda

# Construyen y ejecutan el agente con la interfaz clásica.
from langchain_classic.agents import (
    AgentExecutor,
    create_tool_calling_agent,
)

# Mantienen y administran el historial de conversación.
from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory

# Define esquemas y restricciones para los argumentos.
from pydantic import BaseModel, Field

# Bibliotecas incluidas en Python.
import json
import math

# Permite construir rutas de archivos.
from pathlib import Path

# Permite registrar fechas con zona horaria.
from datetime import datetime, timezone

# Genera identificadores para relacionar cálculos y registros.
from uuid import uuid4


# 2. CONFIGURACIONES

# Localiza la carpeta principal del proyecto.
RAIZ = Path(__file__).resolve().parents[1]
CARPETA_DATOS = RAIZ / "docs"

ARCHIVO_TRAZAS = CARPETA_DATOS / "trazas_hcp.jsonl"
ARCHIVO_REGISTROS = CARPETA_DATOS / "registros_hcp.jsonl"
ARCHIVO_APROBACIONES = CARPETA_DATOS / "aprobaciones_hcp.jsonl"

# Carga el .env desde la carpeta principal.
load_dotenv(RAIZ / ".env")

# Conserva el modelo del ejemplo anterior.
MODELO = "gemini-3.6-flash"


# 3. ESCRITURA DE ARCHIVOS

def guardar_jsonl(ruta: Path, registro: dict) -> None:
    """Agrega un objeto JSON como una nueva línea del archivo."""

    ruta.parent.mkdir(parents=True, exist_ok=True)

    # Prepara el texto antes de abrir el archivo.
    # allow_nan=False rechaza números no finitos.
    texto = json.dumps(
        registro,
        ensure_ascii=False,
        allow_nan=False,
    )

    with ruta.open("a", encoding="utf-8") as archivo:
        archivo.write(texto + "\n")


def fecha_actual() -> str:
    """Devuelve la fecha y hora UTC."""

    return datetime.now(timezone.utc).isoformat()


def formatear_numero(valor: float, decimales: int = 2) -> str:
    """Presenta punto de miles y coma decimal."""

    return f"{valor:,.{decimales}f}".translate(
        str.maketrans({",": ".", ".": ","})
    )


# 4. MEMORIA Y RESULTADOS DE TRABAJO

# Mantiene las conversaciones mientras el programa está abierto.
historiales = {}

# Mantiene los cálculos separados por sesión.
# Los valores se crean en Python, no a partir de la respuesta redactada.
calculos_por_sesion = {}

# Registra las aprobaciones durante esta ejecución.
registro_aprobaciones = []


def obtener_historial(session_id: str):
    """Recupera o crea el historial de una sesión."""

    if session_id not in historiales:
        historiales[session_id] = InMemoryChatMessageHistory()

    return historiales[session_id]


# 5. GUÍA INTERNA

# Estas orientaciones están escritas dentro del código.
# No representan una lectura de los PDF del proyecto.
GUIA_HCP = {
    "objetivo": (
        "Definir el propósito del estudio, el uso previsto "
        "de los resultados y sus destinatarios."
    ),
    "electricidad": (
        "Registrar consumo, unidad, período y año, proceso asociado "
        "y fuente documental. Distinguir consumos exclusivos "
        "y compartidos. Relacionar la producción del mismo período."
    ),
    "periodos": (
        "Comprobar que consumo y producción correspondan al mismo "
        "período antes de relacionarlos directamente."
    ),
}


# 6. ESQUEMAS DE VALIDACIÓN

class ArgumentosConsultaGuia(BaseModel):
    """Define la consulta permitida a la guía."""

    tema: str = Field(
        min_length=1,
        description="Tema: objetivo, electricidad o periodos.",
    )


class ArgumentosElectricidad(BaseModel):
    """Define un cálculo parcial de emisiones eléctricas."""

    consumo_kwh: float = Field(
        ge=0,
        allow_inf_nan=False,
        description="Consumo proporcionado por el usuario, en kWh.",
    )

    factor_kgco2e_kwh: float = Field(
        ge=0,
        allow_inf_nan=False,
        description=(
            "Factor proporcionado por el usuario en kgCO2e/kWh. "
            "No debe inventarse."
        ),
    )

    proceso: str = Field(
        min_length=1,
        description="Proceso al que corresponde el consumo.",
    )

    periodo: str = Field(
        min_length=1,
        description="Período y año indicados por el usuario.",
    )


# 7. APROBACIÓN HUMANA

def esperar_aprobacion(mensaje: str) -> bool:
    """Espera una decisión explícita de la persona en la terminal."""

    try:
        respuesta = input(mensaje)
    except (EOFError, KeyboardInterrupt):
        return False

    # Solo la letra s significa aprobación.
    return respuesta.strip().lower() == "s"


def registrar_aprobacion(
    session_id: str,
    calculo_id: str,
    aprobado: bool,
) -> None:
    """Conserva la decisión en memoria y en un archivo."""

    registro = {
        "timestamp": fecha_actual(),
        "session_id": session_id,
        "calculo_id": calculo_id,
        "aprobado": aprobado,
    }

    guardar_jsonl(ARCHIVO_APROBACIONES, registro)
    registro_aprobaciones.append(registro)


# 8. CONSTRUCCIÓN DEL AGENTE POR SESIÓN

def construir_agente_con_memoria(session_id: str):
    """
    Construye el agente asociado a una sesión.

    Las herramientas utilizan el identificador recibido desde
    la aplicación. El modelo no lo elige como argumento.
    """

    calculos = calculos_por_sesion.setdefault(session_id, {})

    # HERRAMIENTA 1: CONSULTAR LA GUÍA

    @tool(args_schema=ArgumentosConsultaGuia)
    def consultar_guia_hcp(tema: str) -> str:
        """Consulta la guía interna sobre objetivo, electricidad o periodos."""

        tema = tema.strip().lower()

        if tema == "períodos":
            tema = "periodos"

        return GUIA_HCP.get(
            tema,
            "El tema no está disponible en la guía interna.",
        )

    # HERRAMIENTA 2: CALCULAR ELECTRICIDAD

    @tool(args_schema=ArgumentosElectricidad)
    def calcular_emisiones_electricidad(
        consumo_kwh: float,
        factor_kgco2e_kwh: float,
        proceso: str,
        periodo: str,
    ) -> str:
        """
        Calcula emisiones eléctricas con datos y unidades proporcionados.

        Recibe kWh y kgCO2e/kWh. No convierte unidades ni verifica
        la pertinencia del factor. No guarda el cálculo en el archivo
        de registros confirmados.
        """

        emisiones = consumo_kwh * factor_kgco2e_kwh

        if not math.isfinite(emisiones):
            return "No se calculó: el resultado no es finito."

        calculo_id = str(uuid4())

        # Conserva los valores numéricos originales.
        registro = {
            "calculo_id": calculo_id,
            "timestamp_calculo": fecha_actual(),
            "session_id": session_id,
            "proceso": proceso,
            "periodo": periodo,
            "consumo_kwh": consumo_kwh,
            "factor_kgco2e_kwh": factor_kgco2e_kwh,
            "emisiones_kgco2e": emisiones,
            "factor_verificado": False,
            "alcance_resultado": "Electricidad de una actividad",
            "guardado": False,
        }

        calculos[calculo_id] = registro

        return (
            f"Cálculo ID: {calculo_id}. "
            f"Consumo: {formatear_numero(consumo_kwh)} kWh. "
            f"Factor: {formatear_numero(factor_kgco2e_kwh, 6)} "
            f"kgCO2e/kWh. "
            f"Emisiones: {formatear_numero(emisiones)} kgCO2e. "
            "El factor no fue verificado. "
            "El resultado es parcial y todavía no está guardado "
            "en el archivo de registros confirmados."
        )

    # HERRAMIENTA 3: GUARDAR CON APROBACIÓN

    @tool
    def guardar_calculo_hcp(calculo_id: str) -> str:
        """
        Solicita aprobación humana para guardar un cálculo existente.

        Debe utilizarse cuando el usuario pide guardar un resultado.
        Recibe el identificador devuelto por la herramienta de cálculo.
        """

        # Busca únicamente entre los cálculos de esta sesión.
        registro = calculos.get(calculo_id)

        if registro is None:
            return "No existe ese cálculo en la sesión actual."

        # Evita repetir el guardado dentro de esta ejecución.
        if registro["guardado"]:
            return f"El cálculo {calculo_id} ya está guardado."

        # Muestra los datos reales conservados por la herramienta.
        # No utiliza cifras reescritas por el modelo.
        mensaje = (
            "\nAPROBACIÓN PARA GUARDAR\n"
            f"Proceso: {registro['proceso']}\n"
            f"Período: {registro['periodo']}\n"
            f"Consumo: "
            f"{formatear_numero(registro['consumo_kwh'])} kWh\n"
            f"Factor: "
            f"{formatear_numero(registro['factor_kgco2e_kwh'], 6)} "
            "kgCO2e/kWh (no verificado)\n"
            f"Emisiones: "
            f"{formatear_numero(registro['emisiones_kgco2e'])} kgCO2e\n"
            "¿Se aprueba guardar este registro de prueba? (s/n): "
        )

        aprobado = esperar_aprobacion(mensaje)

        registrar_aprobacion(
            session_id=session_id,
            calculo_id=calculo_id,
            aprobado=aprobado,
        )

        if not aprobado:
            return "El cálculo no se guardó: no fue aprobado."

        # Prepara una copia con información del guardado.
        registro_guardado = {
            **registro,
            "guardado": True,
            "timestamp_guardado": fecha_actual(),
        }

        # Escribe primero y actualiza la memoria después.
        guardar_jsonl(ARCHIVO_REGISTROS, registro_guardado)
        calculos[calculo_id] = registro_guardado

        return (
            f"Cálculo {calculo_id} guardado en registros_hcp.jsonl. "
            "La aprobación de guardado no equivale a una "
            "verificación metodológica o certificación."
        )

    herramientas = [
        consultar_guia_hcp,
        calcular_emisiones_electricidad,
        guardar_calculo_hcp,
    ]

    # PLANTILLA DEL AGENTE

    prompt_agente = ChatPromptTemplate.from_messages([
        (
            "system",
            "Eres un copiloto de huella de carbono de producto. "
            "Responde en español de forma clara y breve. "

            "Consulta la guía interna para los temas disponibles. "
            "No afirmes que consultaste PDF o normas externas. "

            "Utiliza la herramienta de cálculo para electricidad. "
            "Solicita consumo en kWh, factor en kgCO2e/kWh, "
            "proceso y período con año si falta alguno. "
            "No inventes datos ni factores. "
            "Si llegan otras unidades, solicita los datos en las "
            "unidades admitidas por esta herramienta. "

            "Utiliza el historial para interpretar referencias como "
            "'ese consumo' o 'el mismo factor'. "
            "Si existe ambigüedad, solicita aclaración. "

            "Cuando el usuario pida guardar, utiliza guardar_calculo_hcp "
            "con el ID del cálculo correspondiente. "
            "La herramienta solicita la aprobación en la terminal. "
            "No declares un guardado si la herramienta no lo confirma. "

            "Distingue las emisiones de electricidad de la HCP total. "
            "No afirmes verificación ni certificación. "
            "Utiliza punto de miles y coma decimal en las respuestas.",
        ),
        MessagesPlaceholder("chat_history"),
        ("human", "{entrada}"),
        MessagesPlaceholder("agent_scratchpad"),
    ])

    modelo = ChatGoogleGenerativeAI(model=MODELO)

    agente = create_tool_calling_agent(
        modelo,
        herramientas,
        prompt_agente,
    )

    ejecutor_agente = AgentExecutor(
        agent=agente,
        tools=herramientas,
        verbose=True,
        return_intermediate_steps=True,
        max_iterations=6,
    )

    # Mantiene los campos del resultado y convierte output a texto.
    limpiar_salida = RunnableLambda(
        lambda d: {
            **d,
            "output": extraer_texto(d["output"]),
        }
    )

    cadena_agente = ejecutor_agente | limpiar_salida

    return RunnableWithMessageHistory(
        cadena_agente,
        obtener_historial,
        input_messages_key="entrada",
        history_messages_key="chat_history",
        output_messages_key="output",
    )


# 9. PREPARACIÓN DE LA RESPUESTA

def extraer_texto(salida) -> str:
    """Admite texto directo o una lista de bloques de texto."""

    if isinstance(salida, str):
        return salida

    if isinstance(salida, list):
        return "\n".join(
            bloque["text"]
            for bloque in salida
            if isinstance(bloque, dict)
            and isinstance(bloque.get("text"), str)
        )

    raise TypeError("La respuesta no contiene un formato admitido.")


# 10. REGISTRO DE TRAZAS

def registrar_traza(
    session_id: str,
    entrada: str,
    resultado: dict,
) -> None:
    """Guarda las acciones observables de una ejecución."""

    registro = {
        "timestamp": fecha_actual(),
        "session_id": session_id,
        "entrada": entrada,
        "acciones": [
            {
                "herramienta": accion.tool,
                "argumentos": accion.tool_input,
                "observacion": observacion,
            }
            for accion, observacion
            in resultado.get("intermediate_steps", [])
        ],
        "respuesta_final": resultado.get("output", ""),
    }

    guardar_jsonl(ARCHIVO_TRAZAS, registro)


# 11. EJECUCIÓN DE UN TURNO

def ejecutar_turno(agente_con_memoria, session_id: str, entrada: str):
    """Ejecuta una consulta y registra el resultado o el error."""

    config = {
        "configurable": {
            "session_id": session_id,
        }
    }

    print("\nCONSULTA:")
    print(entrada)

    try:
        resultado = agente_con_memoria.invoke(
            {"entrada": entrada},
            config,
        )

    except Exception as error:
        # También conserva una traza si la ejecución falla.
        guardar_jsonl(
            ARCHIVO_TRAZAS,
            {
                "timestamp": fecha_actual(),
                "session_id": session_id,
                "entrada": entrada,
                "estado": "error",
                "tipo_error": type(error).__name__,
                "detalle": str(error),
            },
        )

        print("No se pudo completar la consulta:", error)
        return None

    # Un fallo de escritura no significa que el cálculo no se haya ejecutado.
    try:
        registrar_traza(session_id, entrada, resultado)
    except (OSError, TypeError, ValueError) as error:
        print("No se pudo guardar la traza:", error)

    print("\nRESPUESTA:")
    print(resultado["output"])

    return resultado


# 12. PRUEBA DEL PROGRAMA

if __name__ == "__main__":

    session_id = "estudio_poleas_001"

    agente_con_memoria = construir_agente_con_memoria(session_id)

    # Primera consulta: utiliza la guía interna.
    ejecutar_turno(
        agente_con_memoria,
        session_id,
        "¿Qué datos debo recopilar sobre la electricidad?",
    )

    # Segunda consulta: calcula con valores ficticios.
    ejecutar_turno(
        agente_con_memoria,
        session_id,
        (
            "Para una prueba de fabricación de poleas de enero de 2026, "
            "el consumo exclusivo del proceso fue 1.000 kWh. "
            "El factor ficticio es 0,2 kgCO2e/kWh. "
            "Calcula las emisiones sin guardar el registro."
        ),
    )

    # Tercera consulta: utiliza el contexto anterior.
    ejecutar_turno(
        agente_con_memoria,
        session_id,
        (
            "¿Y cuánto sería con el doble de consumo, "
            "manteniendo los demás datos? No lo guardes todavía."
        ),
    )

    # Cuarta consulta: solicita el guardado del último cálculo.
    # La herramienta pedirá escribir s o n en la terminal.
    ejecutar_turno(
        agente_con_memoria,
        session_id,
        "Guarda el último cálculo, el que utiliza el doble de consumo.",
    )