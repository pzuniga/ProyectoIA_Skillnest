
"""
Matriz de riesgos del Copiloto HCP.

Unidad U2.7 - Seguridad y gobernanza.
Bloque 32 - Matriz de riesgos y versionado de prompts.

Adaptacion de las lecciones 62 y 63 de SkillNest.
"""


# ============================================================
# 1. CALCULO DEL PUNTAJE DE RIESGO
# ============================================================

def puntaje_riesgo(probabilidad, impacto):

    return probabilidad * impacto


# ============================================================
# 2. CLASIFICACION DEL RIESGO
# ============================================================

def categoria_riesgo(puntaje):

    if puntaje >= 15:

        return "CRITICO"

    if puntaje >= 9:

        return "ALTO"

    if puntaje >= 4:

        return "MEDIO"

    return "BAJO"


# ============================================================
# 3. ANALISIS DE SENSIBILIDAD DEL RIESGO
# ============================================================

def esta_en_el_limite(probabilidad, impacto):

    categoria_actual = categoria_riesgo(
        puntaje_riesgo(probabilidad, impacto)
    )

    vecinos = [

        (probabilidad + 1, impacto),

        (probabilidad - 1, impacto),

        (probabilidad, impacto + 1),

        (probabilidad, impacto - 1)

    ]

    for p2, i2 in vecinos:

        if not (1 <= p2 <= 5 and 1 <= i2 <= 5):

            continue

        if categoria_riesgo(
            puntaje_riesgo(p2, i2)
        ) != categoria_actual:

            return True

    return False


# ============================================================
# 4. IDENTIFICACION DE RIESGOS DEL COPILOTO HCP
# ============================================================

# Las valoraciones corresponden a estimaciones tecnicas
# revisadas para el estado actual del proyecto.

mis_riesgos = [

    # --------------------------------------------------------
    # R01. Recuperacion normativa incompleta
    # --------------------------------------------------------

    {
        "riesgo": (
            "R01. Recuperacion incompleta de fragmentos "
            "normativos relevantes para responder consultas HCP"
        ),
        "probabilidad": 4,
        "impacto": 5,
        "mitigacion": (
            "Evaluacion comparativa de configuraciones k=3 y k=6 "
            "y pruebas de recuperacion documental en "
            "consulta_rag_proyecto.py (Bloque 28)"
        )
    },

    # --------------------------------------------------------
    # R02. Respuestas metodologicas incompletas
    # --------------------------------------------------------

    {
        "riesgo": (
            "R02. Generacion de respuestas que omiten requisitos, "
            "recomendaciones o condiciones metodologicas"
        ),
        "probabilidad": 4,
        "impacto": 4,
        "mitigacion": (
            "Instrucciones para distinguir requisitos, "
            "recomendaciones y permisos, y citar fuentes "
            "en registro_rag_proyecto.py y "
            "prevencion_prompt_inyection_proyecto.py "
            "(Bloques 28 y 31)"
        )
    },

    # --------------------------------------------------------
    # R03. Inyeccion directa de prompts
    # --------------------------------------------------------

    {
        "riesgo": (
            "R03. Inyeccion directa de instrucciones maliciosas "
            "mediante consultas del usuario"
        ),
        "probabilidad": 3,
        "impacto": 4,
        "mitigacion": (
            "Deteccion de patrones sospechosos mediante "
            "detectar_inyeccion() y bloqueo con "
            "IntentoDeInyeccionError antes de acceder "
            "al recuperador documental (Bloque 31)"
        )
    },

    # --------------------------------------------------------
    # R04. Inyeccion indirecta de prompts
    # --------------------------------------------------------

    {
        "riesgo": (
            "R04. Inyeccion indirecta mediante instrucciones "
            "maliciosas contenidas en documentos recuperados"
        ),
        "probabilidad": 3,
        "impacto": 5,
        "mitigacion": (
            "Filtro de documentos sospechosos mediante "
            "filtrar_documentos(), separacion de roles, "
            "delimitacion del contexto y registro de incidentes "
            "en logs_rag_proyecto.py (Bloque 31)"
        )
    },

    # --------------------------------------------------------
    # R05. Modificacion no autorizada de prompts
    # --------------------------------------------------------

    {
        "riesgo": (
            "R05. Modificacion no autorizada de instrucciones "
            "del prompt de sistema del Copiloto HCP"
        ),
        "probabilidad": 2,
        "impacto": 5,
        "mitigacion": (
            "Registro de versiones mediante RegistroDePrompts, "
            "huellas SHA-256, comparacion con diff_prompts() "
            "y grafo de supervision con interrupt(). "
            "Pendiente de integrar al despliegue real "
            "(Bloque 32)"
        )
    },

    # --------------------------------------------------------
    # R06. Exposicion de informacion en logs
    # --------------------------------------------------------

    {
        "riesgo": (
            "R06. Exposicion de informacion confidencial "
            "mediante registros operacionales del RAG"
        ),
        "probabilidad": 2,
        "impacto": 5,
        "mitigacion": (
            "Registro de huellas digitales, longitudes "
            "y metadatos en lugar del contenido completo "
            "de consultas, documentos y respuestas "
            "en logs_rag_proyecto.py (Bloque 31)"
        )
    },

    # --------------------------------------------------------
    # R07. Perdida del historial y decisiones
    # --------------------------------------------------------

    {
        "riesgo": (
            "R07. Perdida del historial de versiones y "
            "decisiones de supervision al cerrar el proceso"
        ),
        "probabilidad": 5,
        "impacto": 3,
        "mitigacion": (
            "Registro de versiones mediante RegistroDePrompts "
            "y conservacion temporal del estado con "
            "InMemorySaver(). Persistencia de decisiones "
            "entre reinicios pendiente (Bloque 32)"
        )
    },

    # --------------------------------------------------------
    # R08. Consumo excesivo de recursos
    # --------------------------------------------------------

    {
        "riesgo": (
            "R08. Incremento excesivo de tokens, latencia "
            "y costos por consultas repetidas o contextos "
            "demasiado extensos"
        ),
        "probabilidad": 3,
        "impacto": 3,
        "mitigacion": (
            "Registro de latencia, tokens y costos estimados "
            "en registro_rag_proyecto.py y registro de "
            "consumo_llm en logs_rag_proyecto.py "
            "(Bloques 28 y 31)"
        )
    },

    # --------------------------------------------------------
    # R09. Perdida de trazabilidad documental
    # --------------------------------------------------------

    {
        "riesgo": (
            "R09. Perdida de correspondencia entre las citas "
            "de una respuesta y los documentos recuperados"
        ),
        "probabilidad": 2,
        "impacto": 4,
        "mitigacion": (
            "Conservacion de identificadores y metadatos, "
            "renumeracion de referencias mediante "
            "formatear_contexto_seguro() y correlacion "
            "de eventos con trace_id (Bloques 28 y 31)"
        )
    },

    # --------------------------------------------------------
    # R10. Respuestas sin evidencia suficiente
    # --------------------------------------------------------

    {
        "riesgo": (
            "R10. Generacion de afirmaciones metodologicas "
            "sin evidencia documental suficiente"
        ),
        "probabilidad": 3,
        "impacto": 5,
        "mitigacion": (
            "Bloqueo de generacion cuando no existen "
            "documentos aceptados e instrucciones para "
            "reconocer insuficiencia de evidencia. "
            "No garantiza suficiencia de contextos "
            "no vacios (Bloques 28 y 31)"
        )
    }

]


# ============================================================
# 4.1. PUNTOS DE SUPERVISION HUMANA
# ============================================================

# Roles de supervision:
#
# Responsable del proyecto:
# Gestion tecnica, seguridad, mantenimiento y consumo.
#
# Revisor tecnico:
# Revision independiente de aspectos metodologicos,
# evidencia normativa y cambios relevantes del sistema.
#
# Los riesgos R01, R02 y R10 cuentan con supervision
# humana integrada al servicio RAG mediante LangGraph.
#
# Los demas puntos corresponden a procedimientos
# de revision tecnica y operativa.

puntos_supervision = {

    "R01": (
        "Revisor tecnico: validar la cobertura documental "
        "antes de liberar una respuesta normativa. "
        "Supervision integrada mediante LangGraph "
        "y verificada en los ensayos del Gate 2."
    ),

    "R02": (
        "Revisor tecnico: validar los requisitos, "
        "recomendaciones y condiciones metodologicas "
        "antes de liberar la respuesta. "
        "Control integrado en grafo_supervision_rag_proyecto.py."
    ),

    "R03": (
        "Responsable del proyecto: revisar incidentes "
        "y falsos positivos antes de modificar los filtros."
    ),

    "R04": (
        "Responsable del proyecto: revisar documentos "
        "sospechosos antes de reincorporarlos al corpus."
    ),

    "R05": (
        "Revisor tecnico: aprobar o rechazar nuevas "
        "versiones del prompt antes de su activacion. "
        "Integracion de este control al despliegue pendiente."
    ),

    "R06": (
        "Responsable del proyecto: revisar informacion "
        "sensible antes de publicar o compartir los logs. "
        "Auditoria implementada en "
        "auditoria_privacidad_proyecto.py."
    ),

    "R07": (
        "Responsable del proyecto: verificar la conservacion "
        "del historial y las decisiones de supervision. "
        "Persistencia entre reinicios pendiente."
    ),

    "R08": (
        "Responsable del proyecto: revisar el consumo "
        "de tokens, latencia y costos antes de aumentar "
        "la capacidad de operacion."
    ),

    "R09": (
        "Revisor tecnico: comprobar la correspondencia "
        "entre las afirmaciones y las fuentes citadas."
    ),

    "R10": (
        "Revisor tecnico: verificar la suficiencia "
        "de evidencia antes de liberar una respuesta. "
        "Control demostrado mediante el rechazo "
        "del escenario EF03 del Gate 2."
    )

}

# ============================================================
# 5. CALCULO Y PRESENTACION DE LA MATRIZ DE RIESGOS
# ============================================================

if __name__ == "__main__":

    print("--- MATRIZ DE RIESGOS DEL COPILOTO HCP ---")


    # --------------------------------------------------------
    # 5.1. Calculo del puntaje y categoria de cada riesgo
    # --------------------------------------------------------

    for r in mis_riesgos:

        r["puntaje"] = puntaje_riesgo(
            r["probabilidad"],
            r["impacto"]
        )

        r["categoria"] = categoria_riesgo(
            r["puntaje"]
        )


    # --------------------------------------------------------
    # 5.2. Analisis de sensibilidad
    # --------------------------------------------------------

    for r in mis_riesgos:

        r["al_limite"] = esta_en_el_limite(
            r["probabilidad"],
            r["impacto"]
        )


    # --------------------------------------------------------
    # 5.3. Ordenamiento y presentacion de los riesgos
    # --------------------------------------------------------

    print("\n--- RIESGOS ORDENADOS POR CRITICIDAD ---")

    for r in sorted(
        mis_riesgos,
        key=lambda x: -x["puntaje"]
    ):

        marca = "[AL LIMITE]" if r["al_limite"] else ""

        print(
            f"{r['categoria']:8} "
            f"({r['puntaje']:2}) - "
            f"{r['riesgo']} {marca}"
        )


    # --------------------------------------------------------
    # 5.4. Riesgos que requieren revision de la valoracion
    # --------------------------------------------------------

    print("\n--- REVISION DE RIESGOS AL LIMITE ---")

    for r in mis_riesgos:

        if r["al_limite"]:

            print(
                "revisar con otra persona:",
                r["riesgo"]
            )


    # --------------------------------------------------------
    # 5.5. Presentacion de las medidas de mitigacion
    # --------------------------------------------------------

    print("\n--- MEDIDAS DE MITIGACION ---")

    for r in sorted(
        mis_riesgos,
        key=lambda x: -x["puntaje"]
    ):

        print(
            f"\n{r['categoria']} "
            f"({r['puntaje']}) - "
            f"{r['riesgo']}"
        )

        print("Probabilidad:", r["probabilidad"])

        print("Impacto:", r["impacto"])

        print("Mitigacion:", r["mitigacion"])


    # --------------------------------------------------------
    # 5.6. Puntos de supervision humana
    # --------------------------------------------------------

    print("\n--- PUNTOS DE SUPERVISION HUMANA ---")

    for r in sorted(
        mis_riesgos,
        key=lambda x: -x["puntaje"]
    ):

        if r["categoria"] in ("ALTO", "CRITICO"):

            identificador = r["riesgo"].split(".")[0]

            print(
                f"\n{r['categoria']} "
                f"({r['puntaje']}) - "
                f"{r['riesgo']}"
            )

            print(
                "Supervision:",
                puntos_supervision[identificador]
            )

