# Herramientas personalizadas
# Memoria, aprobación humana y trazabilidad


# 1. BIBLIOTECAS

# python-dotenv permite cargar variables desde un archivo .env.
# Puede utilizarse para disponer de credenciales y configuraciones.
from dotenv import load_dotenv

# langchain-core contiene componentes básicos de LangChain.
# @tool convierte una función en una herramienta para el agente.
from langchain_core.tools import tool

# ChatPromptTemplate construye mensajes con roles y campos variables.
# MessagesPlaceholder incorpora listas de mensajes dentro del prompt.
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

# Incorpora una función de Python como paso de una cadena.
from langchain_core.runnables import RunnableLambda

# Conecta LangChain con modelos Gemini.
from langchain_google_genai import ChatGoogleGenerativeAI

# langchain-classic contiene las interfaces clásicas de agentes.
from langchain_classic.agents import (
    # Coordina las llamadas al modelo y a las herramientas.
    AgentExecutor,

    # Construye un agente capaz de solicitar herramientas.
    create_tool_calling_agent,
)

# Pydantic define esquemas y valida argumentos.
# ValidationError se importa, pero no se utiliza directamente.
from pydantic import BaseModel, Field, ValidationError

# Guarda mensajes de conversación en la memoria del proceso.
from langchain_core.chat_history import InMemoryChatMessageHistory

# Recupera y actualiza el historial correspondiente a cada sesión.
from langchain_core.runnables.history import RunnableWithMessageHistory


# Las siguientes bibliotecas forman parte de Python.

# Permite intercambiar respuestas entre hilos mediante una cola.
import queue

# Permite ejecutar la lectura del teclado en un hilo separado.
import threading

# Permite acceder a información y funciones del intérprete.
# En este código no se utiliza.
import sys

# datetime obtiene fechas y horas.
# timezone permite indicar que una fecha corresponde a UTC.
from datetime import datetime, timezone

# Convierte estructuras de Python a texto JSON.
import json


# 2. CONFIGURACIONES E INICIALIZACIONES

# Carga las variables del archivo .env.
load_dotenv()

# Configura el modelo; todavía no envía la consulta del usuario.
modelo = ChatGoogleGenerativeAI(model="gemini-3.6-flash")


# 3. PERSISTENCIA Y TRAZABILIDAD

# Guarda información de una ejecución en un archivo.
# -> None indica que la función no devuelve un resultado útil.
def registrar_traza(session_id: str, entrada: str, resultado: dict) -> None:
    """resultado = {"intermediate_steps": [
        {
        "AgentAction": {
                "tool": x,
                "tool_input": argumentos   
            },
        "str_observation": respuesta de la herramienta
        },
    ]}
    """

    # La descripción anterior ilustra el contenido de los pasos.
    # En la ejecución real, intermediate_steps contiene pares:
    # (objeto de acción, resultado de la herramienta).
    # No contiene necesariamente diccionarios con esa estructura.

    # Construye un registro con datos de la ejecución.
    registro = {
        # Obtiene una fecha con zona horaria UTC.
        # isoformat() la convierte a texto e incluye el desplazamiento UTC.
        "timestamp": datetime.now(timezone.utc).isoformat(),

        # Identifica la conversación.
        "session_id": session_id,

        # Conserva el mensaje que inició esta ejecución.
        "entrada": entrada,

        # Construye una lista de acciones mediante una comprensión de listas.
        "acciones": [
            {
                # Nombre de la herramienta solicitada.
                "herramienta": accion.tool,

                # Argumentos enviados a esa herramienta.
                "argumentos": accion.tool_input,

                # Resultado devuelto por la herramienta.
                "observacion": observacion
            }

            # Desempaqueta cada par en dos variables.
            # Si no existe intermediate_steps, utiliza una lista vacía.
            for accion, observacion in resultado.get("intermediate_steps", [])
        ],

        # Conserva la respuesta final.
        # Si no existe output, utiliza una cadena vacía.
        "respuesta_final": resultado.get("output", "")
    }

    # Abre el archivo en modo "a": agrega contenido al final.
    # Si el archivo no existe, lo crea.
    # La ruta depende de la carpeta desde la que se ejecuta el programa.
    # with cierra el archivo automáticamente al terminar el bloque.
    with open("trazas_agente.jsonl", "a", encoding="utf-8") as archivo:

        # Convierte el registro a JSON y agrega un salto de línea.
        # ensure_ascii=False conserva tildes y otros caracteres legibles.
        # Cada línea representa una ejecución independiente.
        archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")

    # JSONL contiene un objeto JSON por línea.
    # No es una única lista JSON que contiene todos los registros.
    #
    # LIMITACIÓN:
    # json.dumps() requiere valores compatibles con JSON.
    # Si una observación contiene un objeto no serializable,
    # esta escritura puede producir TypeError.


# 4. AUDITORÍA Y APROBACIÓN HUMANA

# Almacena decisiones de aprobación durante la ejecución.
# Esta lista no se guarda automáticamente en el archivo de trazas.
registro_aprobaciones = []


def esperar_aprobacion(mensaje: str, tiempo_limite_segundos: int = 15) -> bool:

    # Crea una cola para recibir la respuesta del hilo.
    cola_respuesta = queue.Queue()

    # Define la función que solicitará la entrada de teclado.
    def pedir_entrada():
        try:
            # Muestra el mensaje y espera texto seguido de Enter.
            texto = input(mensaje)

            # Normaliza la respuesta antes de enviarla a la cola.
            cola_respuesta.put(texto.strip().lower())

        except(EOFError, KeyboardInterrupt):
            # Si input() recibe estas excepciones, coloca una respuesta vacía.
            cola_respuesta.put("")

    # Prepara un hilo para ejecutar pedir_entrada().
    # daemon=True permite cerrar el programa aunque ese hilo siga esperando.
    hilo = threading.Thread(target=pedir_entrada, daemon=True)
    hilo.start()

    try:
        # Espera una respuesta durante el tiempo indicado.
        respuesta = cola_respuesta.get(timeout=tiempo_limite_segundos)

        # Únicamente "s" significa aprobación.
        return respuesta == "s"

    except queue.Empty:
        # Se ejecuta cuando no llega una respuesta dentro del plazo.
        print("Tiempo de espera agotado. Solicitud denegada por timeout")
        return False

    # LIMITACIÓN:
    # El timeout termina la espera de la cola, pero no cancela input().
    # El hilo puede seguir esperando y afectar posteriores lecturas de teclado.


def registrar_aprobacion(herramienta: str, argumentos: dict, aprobado: bool) -> None:

    # Agrega una decisión a la lista de auditoría en memoria.
    registro_aprobaciones.append({
        "herramienta": herramienta,
        "argumentos": argumentos,
        "aprobado": aprobado,

        # Utiliza la hora local sin indicar una zona horaria.
        # Es diferente al timestamp UTC utilizado en registrar_traza().
        "fecha_hora": datetime.now().isoformat() #2026-11-10T15:56:10
    })


# 5. ESQUEMA DE VALIDACIÓN

# Hereda de BaseModel para definir argumentos validados.
class ArgumentosConsultaEnvio(BaseModel): #class ClaseHija(ClasePadre):
    """
    Esquema para documentar y validar argumentos campo por campo ante el LLM.
    """

    # Campo obligatorio de texto.
    # La descripción orienta al modelo sobre el dato esperado.
    # No comprueba que ese número exista en ESTADOS.
    numero_seguimiento: str = Field(
        description="Número de seguimiento del envío, por ejemplo 'AR129012'."
    )

    # Campo opcional que utiliza False si no se proporciona.
    incluir_historial: bool = Field(
        default= False,
        description="Si es True, incluye en historial completo de los estados, no solo el actual."
    )


# 6. DATOS SIMULADOS

# Representa registros de ejemplo.
# No existe conexión a una base de datos o transportista.
ESTADOS = {
    "AR12345": {
        "actual": "En tránsito, entrega estimada de 2 días",
        "historial": [
            "Recibido en depósito",
            "En tránsito"
        ]
    },
    "AR12346": {
        "actual": "Entregado",
        "historial": [
            "Recibido en depósito",
            "En tránsito"
        ]
    }
}


# 7. HERRAMIENTA DE CONSULTA

# La línea comentada ilustra cómo asignar otro nombre a una herramienta.
#@tool("nuevo_nombre")

# Registra la función utilizando el esquema de argumentos.
@tool(args_schema=ArgumentosConsultaEnvio)
def consultar_estado_envio_detallado(numero_seguimiento: str, incluir_historial: bool = False):
    """
    Consulta el estado de un envío, con la opción de incluir el historial completo.
    """

    # Busca el envío por su identificador.
    envio = ESTADOS.get(numero_seguimiento) #AR12346

    # El bloque comentado ilustra un posible resultado de la búsqueda.
    #envio = {
    #     "actual": "Entregado",
    #     "historial": [
    #         "Recibido en depósito",
    #         "En tránsito"
    #     ]
    # }

    if envio is None:
        return f"No se encontró un envío con el número {numero_seguimiento}."

    # Devuelve solo el estado actual cuando no se solicita historial.
    if not incluir_historial:
        return envio["actual"]

    # Une los movimientos registrados mediante comas.
    historial = ", ".join(envio["historial"])

    return f"{envio['actual']} (historial: {historial})"


# 8. HERRAMIENTA DE CÁLCULO

@tool
def calcular_costo_envio(peso_kg: float, distancia_km: float) -> str:
    """Calcula el costo estimado de un envío según su peso y la distancia a recorrer.
    Usar cuando el usuario pregunta cuánto va a costar enviar algo."""

    # Aplica una fórmula de ejemplo.
    # No consulta tarifas reales ni impide valores negativos.
    costo = 500 + (peso_kg * 120) + (distancia_km * 3)

    # Presenta dos decimales con punto decimal.
    return f"El costo estimado es de ${costo:.2f}"


# 9. HERRAMIENTA CON APROBACIÓN HUMANA

@tool
def generar_reembolso(numero_pedido: str, monto: float) -> str:
    """
    Generar un reembolso económico para un pedido. Acción irreversible: requiere aprobación humana antes de ejecutarse.
    """

    # Muestra el pedido y monto para solicitar una decisión humana.
    mensaje = f"[SUPERVISIÓN HUMARA REQUERIDA] El usuario solicita reembolsar ${monto} para el pedido {numero_pedido}. ¿Desea aprobar? (s/n): "

    # Espera la aprobación durante un máximo de 15 segundos.
    aprobado = esperar_aprobacion(mensaje, tiempo_limite_segundos=15)

    # Registra tanto aprobaciones como denegaciones.
    registrar_aprobacion(
        herramienta="generar_reembolso",
        argumentos={"numero_pedido": numero_pedido, "monto": monto},
        aprobado=aprobado
    )

    if not aprobado:
        return "Reembolso no aprobado por el supervisor o cancelado por timeout"

    # Aquí se incorporaría una llamada real a un servicio de pagos.
    # Actualmente solo devuelve texto; no transfiere dinero.
    return f"Reembolso de {monto} fue generado con éxito para el pedido {numero_pedido}"


# LISTADO DE HERRAMIENTAS

# Agrupa las tres capacidades disponibles.
herramientas = [consultar_estado_envio_detallado, calcular_costo_envio, generar_reembolso]


# 10. HISTORIAL DE CONVERSACIÓN

# Almacena un historial por identificador de sesión.
historiales = {}

# Este bloque ilustra una estructura, pero no crea registros.
"""
historiales = {
    'cliente_123': {MENSAJES},
    'cliente_345': {MENSAJES},
    'cliente_567': {"Cuánto me cuesta x y y?"}
}
"""


def obtener_historial(session_id: str): #cliente_567

    # Crea un historial vacío para una sesión nueva.
    if session_id not in historiales:
        historiales[session_id] = InMemoryChatMessageHistory()

    return historiales[session_id]


# 11. CONSTRUCCIÓN DEL AGENTE

prompt_agente = ChatPromptTemplate.from_messages([
    (
        # Define las instrucciones generales.
        "system", "Eres un asistente de logística que responde preguntas usando las herramientas disponibles."
    ),

    # Incorpora los mensajes anteriores de la sesión.
    MessagesPlaceholder("chat_history"),

    # Incorpora la consulta actual.
    ("human", "{entrada}"),

    # Incorpora llamadas a herramientas y sus resultados
    # durante la ejecución actual.
    MessagesPlaceholder("agent_scratchpad")
])

agente = create_tool_calling_agent(modelo, herramientas, prompt_agente)

ejecutor_agente = AgentExecutor(
    agent=agente,
    tools=herramientas,

    # Muestra información de ejecución en la consola.
    verbose=True,

    # Incluye los pares acción y observación en el diccionario de resultado.
    # Permite que registrar_traza() recupere las herramientas utilizadas.
    return_intermediate_steps=True
)


# 12. PREPARACIÓN DE LA SALIDA

# **d desempaqueta los campos del diccionario dentro de otro diccionario.
# No corresponde aquí a una declaración de parámetros **kwargs.
#
# El nuevo diccionario conserva intermediate_steps y reemplaza output.
# Si output es una lista, toma el texto de su primer bloque.
# Si ya es texto, lo conserva.
#
# LIMITACIÓN:
# Una lista vacía o un primer bloque sin "text" producirían un error.
# Si existen varios bloques, solo se conserva el primero.
limpiar_salida = RunnableLambda(
    lambda d: {**d, "output": d["output"][0]["text"] if isinstance(d.get("output"), list) else d.get("output")}
)

# Ejecuta el agente y después prepara su salida.
cadena_agente = ejecutor_agente | limpiar_salida


# 13. CONEXIÓN DE LA MEMORIA

agente_con_memoria = RunnableWithMessageHistory(
    cadena_agente,

    # Recupera el historial utilizando session_id.
    obtener_historial,

    # Clave del mensaje actual.
    input_messages_key="entrada",

    # Clave de los mensajes anteriores dentro del prompt.
    history_messages_key="chat_history",

    # Clave de la respuesta que se añade al historial.
    output_messages_key="output"
)

# La conversación y las aprobaciones permanecen solo en memoria.
# El archivo JSONL conserva las trazas escritas, pero este código
# no las lee para reconstruir los historiales al reiniciar.


# 14. EJECUCIÓN

if __name__ == "__main__":

    # Los siguientes ejemplos están comentados y no se ejecutan.

    # resultado = ejecutor_agente.invoke(
    #     {"entrada": "¿Cuál es el estado del envío AR12345, con su historial?"}
    # )

    #print("Respuesta: ", resultado["output"][0]["text"])

    # config1 = {"configurable": {"session_id": "cliente_456"}}
    # resultado1 = agente_con_memoria.invoke(
    #     {"entrada": "¿Cuál es el estado del envío AR12345, con su historial?"},
    #     config1
    # )

    # print("Turno 1: ", resultado1["output"])

    # resultado2 = agente_con_memoria.invoke(
    #     {"entrada": "¿Y ese mismo envío ya fue entregado?"},
    #     config1
    # )

    # print("Turno 2: ", resultado2["output"])

    # config2 = {"configurable": {"session_id": "cliente_567"}}
    # resultado3 = agente_con_memoria.invoke(
    #     {"entrada": "¿Cuánto cuesta enviar un paquete de 3kg a 300km"},
    #     config2
    # )

    # print("Turno 3:", resultado3['output'])

    # resultado4 = agente_con_memoria.invoke(
    #     {"entrada": "¿Y cuánto costaría con el doble de peso?"},
    #     config2
    # )

    # print("Turno 4:", resultado4['output'])

    # config_reembolso = {"configurable": {"session_id": "cliente_123"}}
    # resultado_reembolso = agente_con_memoria.invoke(
    #     {"entrada": "Mi pedido PED123 llegó roto. Exijo un reembolso de mis 25000 pesos."},
    #     config_reembolso
    # )

    # print("Resultado: ", resultado_reembolso)

    # print("Registros de reembolsos:")
    # for registro in registro_aprobaciones:
    #     print(registro)

    # Selecciona la conversación cliente_246.
    # El identificador separa historiales, pero no autentica a una persona.
    config_costo = {"configurable": {"session_id": "cliente_246"}}

    # Define la consulta que se ejecutará.
    entrada = "¿Cuánto me cuesta enviar un paquete de 2.5kg a 50km?"

    # Ejecuta el agente con memoria.
    # El modelo puede solicitar calcular_costo_envio con estos valores.
    resultado_costo = agente_con_memoria.invoke(
        {"entrada": entrada},
        config_costo
    )

    # Imprime la respuesta final preparada por limpiar_salida.
    print(resultado_costo["output"])

    # Guarda la traza de esta ejecución.
    # Recupera session_id desde el diccionario de configuración.
    registrar_traza(session_id=config_costo["configurable"]["session_id"], entrada=entrada, resultado=resultado_costo)

    # Si invoke() falla antes de devolver el resultado,
    # esta llamada a registrar_traza() no llega a ejecutarse.