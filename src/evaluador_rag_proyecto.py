"""Evaluación de recuperación del RAG con referencia etiquetada."""

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

REFERENCIA = RAIZ / "data/resultados/relevancia_electricidad_RAG.json"
RECUPERACION = RAIZ / "docs/evidencias/RAG/recuperacion_iso14067_proyecto.json"
SALIDA = RAIZ / "data/resultados/evaluacion_electricidad_RAG.json"


def cargar_json(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


def calcular_metricas(ids_recuperados, ids_relevantes):
    if len(ids_recuperados) != len(set(ids_recuperados)):
        raise ValueError("Hay IDs recuperados duplicados.")

    if not ids_relevantes:
        raise ValueError("El conjunto de referencia está vacío.")

    aciertos = len(set(ids_recuperados) & ids_relevantes)

    precision = aciertos / len(ids_recuperados) if ids_recuperados else 0.0
    recall = aciertos / len(ids_relevantes)

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall > 0 else 0.0
    )

    return {
        "chunks_recuperados": len(ids_recuperados),
        "chunks_relevantes_recuperados": aciertos,
        "precision": round(precision, 6),
        "recall": round(recall, 6),
        "f1": round(f1, 6),
    }


def main():
    referencia = cargar_json(REFERENCIA)
    recuperacion = cargar_json(RECUPERACION)

    pregunta = referencia["pregunta"]
    ids_relevantes = set(referencia["ids_relevantes"])

    resultados = []

    for consulta in recuperacion["consultas"]:
        if consulta["pregunta"] != pregunta:
            continue

        k = consulta["k"]
        ids = [r["id_chunk"] for r in consulta["resultados"]]

        metricas = calcular_metricas(ids, ids_relevantes)

        resultados.append({
            "k": k,
            **metricas,
        })

    if not resultados:
        raise ValueError("No se encontraron consultas coincidentes.")

    informe = {
        "pregunta": pregunta,
        "estado": referencia["estado"],
        "alcance_revision": referencia["alcance_revision"],
        "total_chunks_relevantes": len(ids_relevantes),
        "resultados": sorted(resultados, key=lambda x: x["k"]),
    }

    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(
        json.dumps(informe, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("\nEVALUACIÓN DE RECUPERACIÓN RAG")
    print("=" * 60)
    print("Estado:", informe["estado"])

    for r in informe["resultados"]:
        print(f"\nk={r['k']}")
        print(f"Precisión:     {r['precision']:.2%}")
        print(f"Exhaustividad: {r['recall']:.2%}")
        print(f"F1-score:     {r['f1']:.2%}")

    print("\nResultados guardados en:", SALIDA)


if __name__ == "__main__":
    main()
