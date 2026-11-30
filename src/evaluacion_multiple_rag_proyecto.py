"""Evaluación consolidada de preguntas del RAG ISO 14067."""

import json
from pathlib import Path

from src.evaluador_rag_proyecto import calcular_metricas


RAIZ = Path(__file__).resolve().parents[1]

CASOS = [
    {
        "referencia": "docs/evidencias/RAG/relevancia_electricidad_RAG.json",
        "recuperacion": "docs/evidencias/RAG/recuperacion_iso14067_proyecto.json",
    },
    {
        "referencia": "docs/evidencias/RAG/relevancia_datos_secundarios_RAG.json",
        "recuperacion": "docs/evidencias/RAG/recuperacion_datos_secundarios_RAG.json",
    },
    {
        "referencia": "docs/evidencias/RAG/relevancia_coproductos_RAG.json",
        "recuperacion": "docs/evidencias/RAG/recuperacion_coproductos_RAG.json",
    },
]

SALIDA = RAIZ / "data/resultados/evaluacion_consolidada_RAG.json"


def cargar_json(ruta_relativa):
    ruta = RAIZ / ruta_relativa

    if not ruta.is_file():
        raise FileNotFoundError(f"No existe: {ruta}")

    return json.loads(ruta.read_text(encoding="utf-8"))


def evaluar_caso(caso):
    referencia = cargar_json(caso["referencia"])
    recuperacion = cargar_json(caso["recuperacion"])

    pregunta = referencia["pregunta"]
    relevantes = set(referencia["ids_relevantes"])

    resultados = []

    for consulta in recuperacion["consultas"]:
        if consulta["pregunta"] != pregunta:
            continue

        ids = [r["id_chunk"] for r in consulta["resultados"]]
        k = consulta["k"]

        if len(ids) > k:
            raise ValueError(f"Más de {k} resultados para k={k}")

        metricas = calcular_metricas(ids, relevantes)

        resultados.append({
            "k": k,
            **metricas,
        })

    if not resultados:
        raise ValueError(
            f"No hay recuperaciones para la pregunta: {pregunta}"
        )

    return {
        "pregunta": pregunta,
        "criterio": referencia["criterio"],
        "estado": referencia["estado"],
        "alcance_revision": referencia["alcance_revision"],
        "total_chunks_relevantes": len(relevantes),
        "resultados": sorted(resultados, key=lambda x: x["k"]),
    }


def main():
    evaluaciones = [evaluar_caso(caso) for caso in CASOS]

    informe = {
        "estado_general": "provisional",
        "total_preguntas": len(evaluaciones),
        "evaluaciones": evaluaciones,
    }

    SALIDA.parent.mkdir(parents=True, exist_ok=True)

    SALIDA.write_text(
        json.dumps(informe, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("\nEVALUACION CONSOLIDADA DEL RAG")
    print("=" * 65)

    for evaluacion in evaluaciones:
        print(f"\nPregunta: {evaluacion['pregunta']}")

        for resultado in evaluacion["resultados"]:
            print(
                f"  k={resultado['k']} | "
                f"Precision={resultado['precision']:.2%} | "
                f"Recall={resultado['recall']:.2%} | "
                f"F1={resultado['f1']:.2%}"
            )

    print("\nPreguntas evaluadas:", len(evaluaciones))
    print("Archivo generado:", SALIDA)


if __name__ == "__main__":
    main()
