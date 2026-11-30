# Decisión fundamentada de estrategia de personalización

- **Proyecto:** Sistema RAG de consulta normativa sobre la NCh-ISO 14067:2019
- **Actividad:** Bloque 30 (Decisión fundamentada de estrategia de personalización)
- **Estrategia seleccionada:** Retrieval-Augmented Generation (RAG)

## 1. El problema

El sistema de consulta normativa sobre la NCh-ISO 14067:2019 presenta limitaciones de exhaustividad en la recuperación de información. Aunque identifica fragmentos semánticamente relacionados con las preguntas del usuario, no siempre recupera todos los requisitos necesarios para generar respuestas técnicas completas.

La evaluación de tres preguntas documentó una exhaustividad media provisional del 36,19 % con `k=3` y del 49,52 % con `k=6`. En particular, la consulta sobre asignación entre coproductos no recuperó los fragmentos correspondientes a los pasos 1 y 2 del procedimiento normativo.

El desafío consiste en mejorar la cobertura, pertinencia y trazabilidad de la información recuperada, manteniendo costos controlados y ciclos rápidos de mejora.

## 2. Resultado del método de decisión

Se aplicó el método de cinco criterios propuesto en el Bloque 30, utilizando las siguientes respuestas:

| Criterio | Respuesta | Fundamento |
|---|---|---|
| Información que cambia mensualmente | **Falso** | El corpus actual corresponde a una edición específica de una norma. No se ha constatado una frecuencia mensual de actualización. |
| Problemas de formato o tono | **Falso (provisional)** | No existe una evaluación de 20 respuestas que demuestre el incumplimiento del umbral establecido. |
| Dataset de al menos 200 ejemplos etiquetados | **Falso** | No se dispone de un conjunto de entrenamiento que cumpla este requisito. |
| Presupuesto limitado o necesidad de iteración rápida | **Verdadero** | Se priorizan los costos controlados y la posibilidad de probar mejoras sin entrenar modelos. |
| Necesidad de múltiples variantes | **Falso** | El alcance actual contempla un asistente normativo, sin variantes personalizadas independientes. |

**Puntuación obtenida:**

| Técnica | Puntuación |
|---|---:|
| RAG | **2 puntos** |
| PEFT | 1 punto |
| Fine-tuning completo | 0 puntos |

El método selecciona RAG sin empate.

Esta puntuación se interpreta como un apoyo a la decisión, no como una demostración de superioridad técnica universal. En particular, el criterio de formato o tono permanece sin evaluación empírica suficiente.

### Análisis de sensibilidad de la decisión

Para comprobar la estabilidad de la estrategia seleccionada se evaluaron
tres escenarios, modificando las condiciones de iteración rápida y las
necesidades de ajuste del formato o tono de las respuestas.

| Escenario | RAG | PEFT | Fine-tuning completo | Resultado |
|---|---:|---:|---:|---|
| Condiciones actuales | 2 | 1 | 0 | RAG |
| Sin necesidad de iteración rápida | 0 | 0 | 0 | Empate |
| Problemas de formato o tono demostrados | 2 | 3 | 1 | PEFT |

**Interpretación:**

En las condiciones actuales, RAG obtiene la mayor puntuación porque
permite realizar mejoras iterativas sin infraestructura de entrenamiento.

Si desapareciera la necesidad de iteración rápida, las tres técnicas
obtendrían cero puntos. Este empate refleja una capacidad insuficiente
del método para discriminar entre alternativas bajo ese escenario.

Si se demostraran problemas de formato o tono en al menos tres de
veinte respuestas, PEFT obtendría la mayor puntuación. Este escenario
es hipotético y no representa una deficiencia comprobada del sistema.

El análisis confirma que la elección de RAG es condicionada y debe
revisarse cuando cambien los requisitos o se disponga de nueva
evidencia. La puntuación debe interpretarse junto con los resultados
de recuperación, la disponibilidad de datos y los recursos técnicos.

## 3. Técnica elegida y justificación

Se selecciona **RAG con recuperación semántica y expansión controlada del contexto normativo**.

La elección se fundamenta en que la principal limitación observada se encuentra en la selección de los fragmentos documentales proporcionados al modelo generativo.

El sistema ya dispone de una arquitectura funcional basada en LangChain, embeddings de Gemini y Chroma, con 318 chunks indexados, metadatos de apartados y procedimientos de evaluación de recuperación.

Mantener RAG permite utilizar esta infraestructura y ensayar mejoras sobre la recuperación, como la incorporación de fragmentos pertenecientes al mismo apartado normativo, sin volver a entrenar el modelo.

Frente a las alternativas:

- **Fine-tuning completo:** no se justifica actualmente porque no existe un conjunto de entrenamiento suficiente ni evidencia de que modificar los parámetros del modelo permita resolver las omisiones documentales identificadas.
- **PEFT:** podría considerarse en una etapa posterior si se demuestra una necesidad específica de ajustar formatos, comportamientos o estilos de respuesta. No resuelve por sí mismo la ausencia de información relevante en el contexto recuperado.
- **RAG:** permite mantener referencias documentales verificables, gestionar el corpus de manera independiente del modelo generativo y evaluar directamente los efectos de las modificaciones al recuperador.

La decisión no implica que el RAG actual sea suficientemente preciso o exhaustivo. Se selecciona como estrategia para continuar su mejora y validación.

## 4. Recursos necesarios para ejecutar la estrategia

**Recursos disponibles:**

| Recurso | Disponibilidad |
|---|---|
| Corpus normativo | 1 documento (NCh-ISO 14067:2019) |
| Fragmentos indexados | 318 chunks |
| Base vectorial persistente | 1 colección de Chroma |
| Modelo de embeddings | Gemini Embedding |
| Modelo de generación | Gemini mediante API |
| Preguntas de evaluación de recuperación | 3 |
| Configuraciones comparadas | `k=3` y `k=6` |
| Métricas instrumentadas | Precisión, exhaustividad, F1, latencia y costo |

**Recursos y actividades pendientes:**

1. **Corpus adicional obligatorio para el alcance documental actual:** 0 documentos identificados. La mejora inicial se realizará sobre los 318 chunks existentes.
2. **Desarrollo:** implementar un mecanismo de recuperación complementaria basado en apartados y metadatos normativos, reutilizando Chroma.
3. **Evaluación:** comparar la nueva estrategia con las dos configuraciones de referencia (`k=3` y `k=6`) sobre las tres preguntas existentes.
4. **Validación:** ampliar y revisar los conjuntos de relevancia para disminuir el riesgo de sobrestimar la exhaustividad de recuperación.
5. **Infraestructura de entrenamiento adicional:** no se contempla utilizar GPUs propias ni ejecutar trabajos de entrenamiento en esta etapa.
6. **Operación:** mantener el índice vectorial, controlar las consultas a la API, registrar tokens y latencias, y asegurar el acceso autorizado al documento normativo.

Los costos de operación dependerán del número de consultas, los tokens enviados al modelo, el uso de embeddings y la infraestructura de ejecución. No se establece un presupuesto de producción porque todavía no se ha definido una carga de trabajo representativa.

**Conclusión:** se mantiene RAG como estrategia de personalización contextual para el proyecto. La siguiente inversión técnica se concentrará en mejorar la recuperación de requisitos normativos y validar cuantitativamente sus resultados, antes de considerar técnicas que requieran entrenamiento del modelo.