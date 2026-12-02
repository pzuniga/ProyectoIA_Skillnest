"""
Minimizacion de registros del Copiloto HCP.
Gate 2 - Criterio NC03.
"""

import json
import hashlib
import re


CAMPOS_SENSIBLES = {
    "pregunta",
    "consulta",
    "entrada",
    "respuesta",
    "respuesta_final",
    "respuesta_generada",
    "prompt",
    "contexto",
    "argumentos",
    "observacion",
    "detalle",
    "input",
    "output",
}

CAMPOS_SECRETOS = {
    "email",
    "correo",
    "rut",
    "telefono",
    "direccion",
    "password",
    "api_key",
}

PATRONES_PII = (
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
    r"(?<!\d)(?:\d{1,2}\.\d{3}\.\d{3}|\d{7,8})-[0-9Kk]\b",
    r"(?<!\d)\+56[\s-]?[2-9](?:[\s-]?\d){8}(?!\d)",
)


def resumir_contenido(valor):

    texto = (
        valor
        if isinstance(valor, str)
        else json.dumps(
            valor,
            ensure_ascii=False,
            sort_keys=True,
            default=str
        )
    )

    return {
        "tipo": type(valor).__name__,
        "longitud": len(texto),
        "contenido_omitido": True,
    }


def minimizar_registro(registro, campo_padre=""):

    if isinstance(registro, dict):

        resultado = {}

        for clave, valor in registro.items():

            nombre = str(clave).lower()

            es_tarifa = (
                campo_padre == "tarifas_usd_por_millon"
                and nombre in ("entrada", "salida")
                and type(valor) in (int, float)
            )

            if nombre in CAMPOS_SECRETOS:

                resultado[f"{clave}_omitido"] = True

            elif nombre in CAMPOS_SENSIBLES and not es_tarifa:

                resultado[f"{clave}_meta"] = (
                    resumir_contenido(valor)
                )

            else:

                resultado[clave] = minimizar_registro(
                    valor,
                    nombre
                )

        return resultado

    if isinstance(registro, list):

        return [
            minimizar_registro(elemento, campo_padre)
            for elemento in registro
        ]

    if isinstance(registro, str):

        if any(
            re.search(patron, registro)
            for patron in PATRONES_PII
        ):
            return "[DATO OMITIDO]"

    return registro
