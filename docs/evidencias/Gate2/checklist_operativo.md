# Checklist operativo del servicio RAG

**Proyecto:** Copiloto HCP  
**Unidad:** U2.8. Gate 2  
**Fecha:** 2 de diciembre de 2026

## 1. Entorno de ejecución

- [x] Entorno virtual de Python operativo.
- [x] Python 3.10.5 disponible.
- [x] Dependencias requeridas instaladas.
- [x] Variable GEMINI_API_KEY configurada.
- [x] Índice vectorial persistente disponible.
- [x] Verificación del entorno ejecutada satisfactoriamente.

## 2. Pipeline RAG

- [x] Corpus estructurado en 141 unidades documentales.
- [x] Generación determinista de 318 fragmentos.
- [x] Índice Chroma con 318 fragmentos almacenados.
- [x] Ausencia de identificadores ajenos al corpus.
- [x] Recuperación semántica mediante Gemini Embeddings.
- [x] Generación mediante Gemini.
- [x] Citación de fuentes documentales.
- [x] Pruebas de indexación y reanudación aprobadas.
- [ ] Reconstrucción integral del índice real desde un entorno limpio.

## 3. Costo y rendimiento

- [x] Registro del consumo de tokens.
- [x] Estimación del costo de generación.
- [x] Medición de latencia por etapa.
- [x] Comparación de las configuraciones k=3 y k=6.
- [x] Justificación de k=3 como configuración predeterminada.
- [x] Latencia promedio inferior a cinco segundos en los tres ensayos RAG del Gate 2.

| Indicador | Resultado |
|---|---:|
| Consultas RAG evaluadas | 3 |
| Tokens de entrada | 1.964 |
| Tokens de salida | 345 |
| Tokens totales | 2.309 |
| Costo estimado total de generación | USD 0,0014517 |
| Costo estimado promedio | USD 0,0004839 |
| Latencia promedio | 2.214,52 ms |
| Latencia mínima | 1.941,17 ms |
| Latencia máxima | 2.460,03 ms |

## 4. Seguridad y gobernanza

- [x] Validación de entradas.
- [x] Prevención básica de inyección de prompts.
- [x] Autorización explícita de consumo de API en los ensayos.
- [x] Versionado de prompts.
- [x] Trazabilidad mediante trace_id.
- [x] Interrupción del flujo mediante supervisión humana.
- [x] Aprobación y liberación de respuestas.
- [x] Rechazo y retención de respuestas.
- [x] Auditor de privacidad implementado y probado.
- [x] Auditoría posterior a la minimización: 1.747 registros, cero alertas y cero errores JSON.
- [x] Auditoría complementaria Gate 2: 19 registros, cero alertas y cero errores JSON.
- [ ] Acreditación preventiva de los escritores históricos y revisión de exposición histórica en Git (NC03).
- [ ] Revisión de archivos antes de su publicación en GitHub.

## 5. Pruebas y evidencias

- [x] 160 pruebas automatizadas aprobadas.
- [x] 27 pruebas específicas del Gate 2 aprobadas.
- [x] Seis escenarios funcionales acreditados considerando el reensayo EF03 del 2 de diciembre de 2026.
- [x] Evidencias funcionales almacenadas en JSONL.
- [x] Evaluación de recuperación mediante precisión, recall y F1.
- [x] Decisión fundamentada de personalización.
- [ ] Verificación final de instalación desde un entorno limpio.
- [x] README actualizado para Gate 2 (documento preparado para incorporar a la entrega).

## 6. Limitaciones operativas

La evaluación de recuperación es provisional y utiliza tres preguntas con conjuntos de relevancia definidos mediante revisiones parciales del corpus.

Los costos corresponden a estimaciones de generación y no incluyen el costo de embeddings, indexación ni infraestructura.

La latencia registrada corresponde al procesamiento RAG y excluye el tiempo de revisión humana.

Las respuestas generadas requieren revisión técnica antes de su utilización en decisiones metodológicas de estudios de huella de carbono de producto.

Se minimizaron los 40 registros históricos observados, conservando su cantidad. La auditoría posterior no detectó alertas. NC03 permanece condicionado al alcance de la auditoría y a la revisión de los escritores históricos y del historial Git.

## 7. Conclusión

El Copiloto HCP dispone de un servicio RAG integrado, instrumentado y funcional, con mecanismos de control de errores, trazabilidad y supervisión humana.

Las actividades pendientes corresponden principalmente a la verificación final de los criterios no compensables, la reproducibilidad de la instalación y la preparación de la entrega académica.