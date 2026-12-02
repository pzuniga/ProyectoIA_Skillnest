# Evaluación de calidad de recuperación RAG

**Proyecto:** Copiloto HCP  
**Unidad:** U2.8. Gate 2. Integración y orquestación  
**Fecha:** 1 de diciembre de 2026

## 1. Objetivo

Evaluar la calidad de recuperación documental del Copiloto HCP mediante las métricas de precisión, exhaustividad y F1-score, comparando dos configuraciones del parámetro k.

## 2. Configuración experimental

El corpus corresponde a la norma NCh-ISO 14067:2019, estructurada en 141 unidades documentales e indexada mediante 318 fragmentos en Chroma.

Se utilizó un tamaño de fragmento de 600 caracteres y un solapamiento de 90 caracteres, preservando la integridad de tablas y figuras.

Se evaluaron tres preguntas metodológicas mediante dos configuraciones de recuperación: k=3 y k=6.

## 3. Resultados

| Configuración | Precisión media | Exhaustividad media | F1 medio |
|---|---:|---:|---:|
| k=3 | 66,67% | 36,19% | 46,67% |
| k=6 | 44,44% | 49,52% | 46,62% |

Los resultados corresponden al promedio aritmético de las métricas individuales de las tres preguntas evaluadas.

## 4. Decisión de configuración

Se selecciona k=3 como configuración predeterminada del servicio RAG para el Gate 2.

Esta decisión se fundamenta en su mayor precisión promedio, un F1-score prácticamente equivalente al obtenido con k=6 y un menor volumen de información recuperada.

En la comparación de una misma pregunta, el aumento de k=3 a k=6 incrementó los tokens de entrada en un 77,2% y el costo estimado de generación en un 33,2%.

La menor latencia observada en la ejecución con k=6 no permite establecer una ventaja de rendimiento, debido al número limitado de mediciones.

## 5. Calidad de recuperación y citación

En el ensayo funcional del Gate 2 se recuperaron los apartados normativos esperados en las tres consultas evaluadas.

Sin embargo, solamente dos de los tres borradores generados citaron el apartado esperado.

El escenario EF03 evidenció que la recuperación de un apartado pertinente no garantiza su utilización efectiva por parte del modelo generativo. En este caso, el supervisor humano rechazó el borrador, impidiendo su publicación.

## 6. Limitaciones

La evaluación de recuperación tiene carácter provisional, debido a que los conjuntos de referencia se definieron mediante revisiones parciales del corpus.

Los resultados muestran limitaciones en la exhaustividad documental y en la cobertura de algunos requisitos normativos.

La validación de referencias comprueba la existencia de las fuentes citadas, pero no garantiza por sí sola la exhaustividad ni la corrección metodológica de las respuestas.

Por este motivo, el servicio incorpora un punto de supervisión humana previo a la publicación de las respuestas.

## 7. Evidencias

- docs/evidencias/RAG/evaluacion_consolidada_RAG.json
- docs/evidencias/RAG/informe_RAG.md
- docs/evidencias/RAG/registros_latencia_costo.jsonl
- docs/evidencias/Gate2/ensayo_validacion_gate2.jsonl
- tests/test_evaluador_rag_proyecto.py

Las seis pruebas automatizadas del evaluador RAG fueron aprobadas.

## 8. Conclusión

La implementación permite aplicar las métricas de recuperación documental estudiadas durante el módulo 2 de Skillnest y fundamentar la selección de una configuración de recuperación considerando calidad, consumo de tokens y costo estimado.

Se conserva la configuración k=3 para el Gate 2, reconociendo sus limitaciones y dejando las posibles mejoras de recuperación para futuras iteraciones del proyecto.
## 9. Actualización del 2 de diciembre de 2026

En el ensayo de cierre, EF01 y EF02 citaron el apartado esperado. EF03 recuperó el apartado esperado pero no lo citó y fue aprobado por error respecto del protocolo. En el reensayo EF03 se citó el apartado esperado y se acreditó el rechazo humano y la retención de la respuesta. Se conservan las dos evidencias, sin sustituir los resultados originales de precisión, recall y F1. La citación referencial no acredita por sí sola la suficiencia metodológica.

- docs/evidencias/Gate2/cierre_gate2_20261202_172842.jsonl
- docs/evidencias/Gate2/reensayo_EF03_20261202.jsonl
