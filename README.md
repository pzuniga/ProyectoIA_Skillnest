# Copiloto HCP | Gate 2

**Programa:** Especialización en Desarrollo con IA Generativa (Accenture - Skillnest)  
**Unidad:** U2.8. Gate 2. Integración y orquestación  
**Autor:** Pablo Andrés Zúñiga Navarrete

## 1. Descripción del proyecto

El Copiloto HCP es un prototipo de asistente de inteligencia artificial orientado a responder consultas metodológicas sobre la huella de carbono de producto, utilizando como fuente documental la norma NCh-ISO 14067:2019.

El proyecto integra los conocimientos adquiridos durante los módulos 1 y 2 del programa, utilizando Python, LangChain, LangGraph, Chroma y los modelos de Gemini.

En Gate 1 se desarrolló la estructura inicial del proyecto, el consumo de la API y la evaluación preliminar de respuestas.

En Gate 2 se incorporó un servicio modular de generación aumentada por recuperación (RAG), con citación de fuentes, observabilidad, controles de seguridad, versionado de prompts y supervisión humana.

## 2. Alcance del Gate 2

El servicio permite:

- Preparar y fragmentar un corpus documental.
- Generar embeddings y persistir un índice vectorial.
- Recuperar fragmentos pertinentes para una consulta.
- Generar respuestas utilizando el contexto recuperado.
- Identificar las fuentes documentales citadas.
- Registrar latencia, tokens y costos estimados.
- Aplicar controles básicos de seguridad.
- Interrumpir el flujo para solicitar aprobación humana.
- Liberar o retener una respuesta según la decisión del supervisor.

El servicio es un prototipo educativo. No constituye una herramienta de certificación normativa ni reemplaza la revisión de un especialista en huella de carbono de producto.

## 3. Arquitectura

### Preparación documental

```text
Documento normativo
        |
        v
Preparacion del corpus
        |
        v
Fragmentacion documental
        |
        v
Gemini Embeddings
        |
        v
Base vectorial Chroma
```

### Servicio RAG

```text
Pregunta del usuario
        |
        v
Validacion y controles de seguridad
        |
        v
Recuperacion documental en Chroma
        |
        v
Construccion del prompt
        |
        v
Generacion mediante Gemini
        |
        v
Validacion de citas
        |
        v
Supervision humana mediante LangGraph
        |
        +---- Aprobacion --> Respuesta liberada
        |
        +---- Rechazo -----> Respuesta retenida
```

Los registros estructurados y las métricas de operación permiten realizar el seguimiento de las distintas etapas mediante un identificador de trazabilidad (trace_id).

## 4. Tecnologías utilizadas

| Tecnología | Aplicación |
|---|---|
| Python 3.10.5 | Lenguaje de programación |
| LangChain | Integración de componentes de IA |
| LangGraph | Orquestación y supervisión humana |
| Gemini | Generación de respuestas |
| Gemini Embeddings | Representación vectorial |
| Chroma | Persistencia y recuperación documental |
| PyMuPDF | Preparación del documento normativo |
| Pytest | Pruebas automatizadas |
| JSONL | Registros y evidencias funcionales |
| Git y GitHub | Control de versiones |

Las dependencias y sus versiones se encuentran especificadas en `requirements.txt`.

## 5. Instalación

### 5.1. Requisitos previos

- Git.
- Python 3.10.5, versión utilizada durante el desarrollo.
- Acceso autorizado al documento normativo o corpus preparado.
- Clave de API de Gemini.
- Conexión a internet para las operaciones que utilizan Gemini.

### 5.2. Clonar el repositorio

```powershell
git clone https://github.com/pzuniga/ProyectoIA_Skillnest.git
cd ProyectoIA_Skillnest
```

### 5.3. Crear y activar el entorno virtual

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Si PowerShell bloquea la activación:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

El entorno utilizado para validar Gate 2 corresponde a Windows con Python 3.10.5. La instalación en macOS no ha sido validada para esta entrega.

### 5.4. Instalar las dependencias

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

### 5.5. Configurar las variables de entorno

Windows:

```powershell
Copy-Item .env.example .env
```

macOS:

```bash
cp .env.example .env
```

Editar el archivo `.env` e incorporar una clave válida:

```dotenv
GEMINI_API_KEY=tu_clave_real
```

Las credenciales no deben publicarse en GitHub.

## 6. Preparación del corpus normativo

El documento normativo, el corpus estructurado y la base vectorial no se distribuyen en el repositorio debido a las restricciones aplicables al uso y distribución de la norma.

Para reproducir el servicio completo, se requiere acceso autorizado a dichos recursos.

La ubicación local esperada del documento es:

```text
docs/Biblioteca/NCh-ISO 14067_2019.pdf
```

Para preparar el documento y generar el diagnóstico inicial:

```powershell
python -m src.preparar_norma
```

El procedimiento genera una plantilla para la revisión técnica de los elementos visuales.

Las tablas y figuras deben revisarse y aprobarse antes de exportar el corpus. El archivo de aprobaciones debe corresponder al documento procesado.

Una vez disponible el archivo de aprobaciones validado:

```powershell
python -m src.preparar_norma --aprobaciones data/revision_visuales_iso14067_aprobada.json --exportar-corpus
```

El nombre del archivo de aprobaciones utilizado en este comando es referencial y debe sustituirse por el nombre del archivo efectivamente validado.

El corpus estructurado se almacena en:

```text
data/corpus/nch_iso_14067_2019.json
```

Si se dispone de una copia autorizada del corpus previamente preparado, puede utilizarse directamente sin repetir su preparación.

## 7. Indexación documental

### 7.1. Inspección del corpus

```powershell
python -m src.indexar_norma_proyecto
```

Esta operación prepara los fragmentos sin realizar llamadas a Gemini.

### 7.2. Configuración de referencia

| Parámetro | Valor |
|---|---:|
| Unidades documentales | 141 |
| Fragmentos | 318 |
| Tamaño de fragmento | 600 caracteres |
| Solapamiento | 90 caracteres |
| Fragmentos recuperados por defecto | 3 |

### 7.3. Construcción del índice

La siguiente operación genera embeddings mediante Gemini y requiere autorización para transmitir el contenido documental al proveedor del servicio.

```powershell
python -m src.indexar_norma_proyecto --indexar --permiso-api
```

Si existe una indexación parcial compatible:

```powershell
python -m src.indexar_norma_proyecto --indexar --reanudar --permiso-api
```

### 7.4. Verificar el estado del índice

```powershell
python -m src.indexar_norma_proyecto --estado
```

Resultado observado en el entorno de desarrollo:

```json
{
    "guardados": 318,
    "esperados": 318,
    "pendientes": 0,
    "ids_ajenos": 0
}
```

La reconstrucción completa del índice mediante embeddings remotos en una instalación limpia permanece pendiente de validación para Gate 2.

## 8. Verificación del entorno

Una vez disponibles las dependencias, las credenciales y el índice:

```powershell
python -m src.verificar_entorno_proyecto
```

El resultado esperado es:

```text
Entorno listo para el ensayo del Gate 2
```

## 9. Ensayo funcional del Gate 2

### 9.1. Escenarios preventivos

Estos escenarios no requieren autorizar el consumo de Gemini.

```powershell
python -m src.ensayo_gate2_proyecto --caso EF04 --salida docs/evidencias/Gate2/ensayo_nuevo.jsonl

python -m src.ensayo_gate2_proyecto --caso EF05 --salida docs/evidencias/Gate2/ensayo_nuevo.jsonl

python -m src.ensayo_gate2_proyecto --caso EF06 --salida docs/evidencias/Gate2/ensayo_nuevo.jsonl
```

### 9.2. Escenarios RAG con supervisión humana

Los siguientes escenarios utilizan Gemini:

```powershell
python -m src.ensayo_gate2_proyecto --caso EF01 --permiso-api --salida docs/evidencias/Gate2/ensayo_nuevo.jsonl

python -m src.ensayo_gate2_proyecto --caso EF02 --permiso-api --salida docs/evidencias/Gate2/ensayo_nuevo.jsonl

python -m src.ensayo_gate2_proyecto --caso EF03 --permiso-api --salida docs/evidencias/Gate2/ensayo_nuevo.jsonl
```

Durante la revisión técnica se debe contrastar el borrador con las fuentes recuperadas.

La opción A permite aprobar y liberar una respuesta. La opción R permite rechazarla y mantenerla retenida.

Para reproducir los recorridos del ensayo original, EF01 y EF02 corresponden a aprobación y EF03 a rechazo. Estas decisiones prueban el funcionamiento del mecanismo de supervisión y no sustituyen la evaluación técnica de cada nuevo borrador.

### 9.3. Resultados observados

| Caso | Escenario | Estado final |
|---|---|---|
| EF01 | Datos secundarios | ok |
| EF02 | Asignación entre coproductos | ok |
| EF03 | Factores de emisión de electricidad | rechazado |
| EF04 | Inyección de prompt | bloqueado_seguridad |
| EF05 | Pregunta vacía | entrada_invalida |
| EF06 | Ausencia de autorización | sin_autorizacion |

Los seis escenarios cumplieron el comportamiento funcional esperado considerando el ensayo del 2 de diciembre de 2026 y el reensayo EF03. En el primer intento de EF03 se aprobó el borrador en lugar de rechazarlo; el reensayo acreditó el rechazo y la retención. Se conservan ambos registros.

## 10. Pruebas automatizadas

Para ejecutar las pruebas:

```powershell
python -m pytest -q
```

Resultado observado en el entorno de desarrollo el 2 de diciembre de 2026:

```text
160 passed in 6.01s
```

Pruebas específicas de integración:

```powershell
python -m pytest tests/test_servicio_rag_proyecto.py tests/test_grafo_supervision_rag_proyecto.py tests/test_gate2_proyecto.py -q
```

Resultado observado:

```text
55 passed in 1.51s
```

Pruebas del auditor de privacidad:

```powershell
python -m pytest tests/test_auditoria_privacidad_proyecto.py -v
```

Resultado observado: 14 pruebas aprobadas.

Algunas pruebas dependen de archivos locales, corpus y registros generados durante el desarrollo. Por tanto, la ejecución de toda la suite desde una clonación limpia requiere disponer de los recursos correspondientes.

## 11. Evaluación de recuperación documental

Se evaluaron tres consultas normativas mediante dos configuraciones de recuperación.

| Configuración | Precisión media | Recall medio | F1 medio |
|---|---:|---:|---:|
| k=3 | 66,67% | 36,19% | 46,67% |
| k=6 | 44,44% | 49,52% | 46,62% |

La configuración seleccionada para Gate 2 es k=3, considerando su mayor precisión promedio, un F1 prácticamente equivalente y un menor volumen de contexto.

La evaluación tiene carácter provisional porque los conjuntos de referencia corresponden a revisiones parciales del corpus.

## 12. Costo y latencia

Resultados de los tres escenarios que utilizaron Gemini durante el ensayo funcional:

| Indicador | Resultado |
|---|---:|
| Tokens de entrada | 1.964 |
| Tokens de salida | 345 |
| Tokens totales | 2.309 |
| Costo estimado total de generación | USD 0,0014517 |
| Costo estimado promedio | USD 0,0004839 |
| Latencia promedio | 2.214,52 ms |
| Latencia mínima | 1.941,17 ms |
| Latencia máxima | 2.460,03 ms |

Los costos se estiman mediante las tarifas configuradas en el código. No corresponden a una comprobación de la facturación efectiva ni incluyen todos los costos de operación.

Las mediciones excluyen el tiempo requerido para la revisión humana.

## 13. Personalización

La estrategia seleccionada corresponde a RAG con recuperación semántica mediante Chroma.

La decisión se fundamenta en la necesidad de proporcionar información normativa trazable, mantener costos controlados y realizar mejoras sin entrenar nuevamente el modelo.

La comparación con PEFT y fine-tuning completo se encuentra documentada en:

```text
decision_personalizacion.md
```

## 14. Seguridad y gobernanza

El servicio incorpora:

- Validación de entradas.
- Detección básica de inyección directa e indirecta de prompts.
- Autorización explícita de consumo de API.
- Registro estructurado de eventos.
- Minimización de información en los logs del servicio integrado.
- Versionado de prompts mediante huellas digitales.
- Matriz de riesgos.
- Supervisión humana mediante LangGraph.

Para consultar la matriz de riesgos:

```powershell
python -m src.matriz_riesgos_proyecto
```

Para verificar el registro de versiones:

```powershell
python -m src.registro_prompts_proyecto
```

La versión del prompt utilizada en el ensayo funcional fue v2, identificada mediante la huella `3b78789d8110`.

La auditoría de los tres archivos de registro y evidencias del servicio RAG integrado inspeccionó 917 registros sin detectar alertas ni errores de formato JSON.

La auditoría general inicial identificó 40 registros con campos potencialmente sensibles. Tras minimizar esos registros, conservando los 40, la auditoría de diez archivos inspeccionó 1.747 registros sin alertas ni errores JSON (código de salida 0). La auditoría complementaria de cuatro archivos de evidencias Gate 2 inspeccionó 19 registros sin alertas ni errores JSON. No se ha acreditado la corrección preventiva de todos los escritores históricos ni la ausencia de información sensible en versiones anteriores de Git. La auditoría por patrones no constituye una garantía absoluta de privacidad.

## 15. Estructura principal del Gate 2

```text
ProyectoIA_Skillnest/
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── decision_personalizacion.md
├── src/
│   ├── preparar_norma.py
│   ├── indexar_norma_proyecto.py
│   ├── indexacion_lotes_proyecto.py
│   ├── rag_indexer_proyecto.py
│   ├── consulta_rag_proyecto.py
│   ├── evaluador_rag_proyecto.py
│   ├── evaluacion_multiple_rag_proyecto.py
│   ├── registro_rag_proyecto.py
│   ├── logs_rag_proyecto.py
│   ├── prevencion_prompt_inyection_proyecto.py
│   ├── registro_prompts_proyecto.py
│   ├── matriz_riesgos_proyecto.py
│   ├── verificar_entorno_proyecto.py
│   ├── servicio_rag_proyecto.py
│   ├── grafo_supervision_rag_proyecto.py
│   ├── ensayo_gate2_proyecto.py
│   └── auditoria_privacidad_proyecto.py
├── tests/
└── docs/
    ├── decision_arquitectura.md
    ├── limites_metricas.md
    ├── limites_autonomia_agente.md
    └── evidencias/
        ├── RAG/
        └── Gate2/
```

El árbol presenta los principales componentes relacionados con Gate 2 y no constituye un inventario exhaustivo del repositorio.

## 16. Limitaciones

- El corpus se limita a una edición específica de la norma NCh-ISO 14067.
- La recuperación semántica no garantiza recuperar todos los requisitos pertinentes.
- La existencia de citas no garantiza la corrección metodológica de todas las afirmaciones.
- La detección de información personal y de inyección de prompts utiliza reglas básicas.
- El estado de supervisión se conserva en memoria durante la ejecución.
- No se ha validado la recuperación del estado de supervisión después de reiniciar el proceso.
- La instalación completa desde una clonación limpia de Gate 2 permanece pendiente.
- La herramienta no reemplaza el juicio profesional de un especialista.

## 17. Referencias académicas

El desarrollo se basa en los contenidos, actividades prácticas y actividades Core del módulo 2 de Skillnest, junto con los ejemplos de código entregados por la profesora Cindy Chateau.

Repositorio de referencia de la profesora:

https://github.com/cindychateau/ProyectoIA

Repositorio del proyecto:

https://github.com/pzuniga/ProyectoIA_Skillnest

Las adaptaciones específicas del Copiloto HCP se identifican principalmente mediante el sufijo `_proyecto`.

## 18. Estado de la entrega

El servicio RAG integrado, las pruebas automatizadas y los seis escenarios funcionales han sido ejecutados satisfactoriamente en el entorno local de desarrollo.

La autoevaluación ponderada es 88/100, con un umbral de 80/100. NC01, NC02 (a nivel referencial) y NC04 cuentan con evidencia funcional; NC03 cuenta con auditoría favorable de los registros actuales, con limitaciones preventivas e históricas pendientes de acreditar. La instalación desde una clonación limpia no ha sido validada. La entrega se presenta para evaluación académica sin declarar una aprobación integral no demostrada.

## Resultado final del Gate 2

El Copiloto HCP cumple los criterios de autoevaluación establecidos para la Unidad U2.8 de SkillNest, alcanzando una puntuación ponderada de 88/100, superior al umbral de aprobación de 80/100.

Los cuatro criterios no compensables se consideran cumplidos dentro del alcance funcional evaluado:

- NC01: Pipeline RAG funcional.
- NC02: Citación referencial de fuentes documentales.
- NC03: Privacidad y minimización de registros.
- NC04: Supervisión humana efectiva.

Los seis escenarios funcionales fueron acreditados, incluyendo la aprobación, el rechazo y la retención de respuestas mediante LangGraph.

Los registros históricos observados contenían datos ficticios utilizados durante los ejercicios del programa. Estos registros fueron minimizados y se incorporaron controles preventivos en los mecanismos de persistencia.

Se mantienen documentadas las limitaciones de recuperación documental, cobertura metodológica, detección de información sensible y reproducibilidad desde una instalación limpia.

El desarrollo correspondiente al Gate 2 se considera finalizado y se presenta para evaluación académica.