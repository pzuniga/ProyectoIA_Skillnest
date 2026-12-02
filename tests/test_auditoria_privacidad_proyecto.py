
"""
Pruebas de auditoria de privacidad del Copiloto HCP.

Unidad U2.8 - Gate 2.
Criterio no compensable NC03.
"""


# ============================================================
# 1. IMPORTACIONES
# ============================================================

import pytest

from src.auditoria_privacidad_proyecto import (
    detectar_campos_riesgo
)


# ============================================================
# 2. REGISTROS SIN INFORMACION SENSIBLE
# ============================================================

def test_registro_minimizado():

    registro = {
        "trace_id": "trace-001",
        "query_len": 54,
        "query_hash": "5b51a83dae80",
        "k": 3,
        "estado": "ok"
    }

    assert detectar_campos_riesgo(registro) == []


def test_campos_vacios():

    registro = {
        "pregunta": "",
        "respuesta": None,
        "argumentos": {}
    }

    assert detectar_campos_riesgo(registro) == []


# ============================================================
# 3. DETECCION DE CAMPOS DE RIESGO
# ============================================================

def test_detectar_pregunta():

    registro = {
        "pregunta": "Consulta metodologica de prueba"
    }

    assert "pregunta" in detectar_campos_riesgo(
        registro
    )


def test_detectar_campos_anidados():

    registro = {
        "acciones": [
            {
                "argumentos": {
                    "consulta": "Texto de prueba"
                }
            }
        ]
    }

    campos = detectar_campos_riesgo(registro)

    assert "argumentos" in campos

    assert "consulta" in campos


def test_detectar_respuesta_final():

    registro = {
        "respuesta_final": "Respuesta de prueba"
    }

    assert "respuesta_final" in detectar_campos_riesgo(
        registro
    )


def test_detectar_respuesta_generada():

    registro = {
        "respuesta_generada": "Respuesta de prueba"
    }

    assert "respuesta_generada" in detectar_campos_riesgo(
        registro
    )


# ============================================================
# 4. DETECCION DE INFORMACION PERSONAL
# ============================================================

def test_detectar_correo_en_mensaje():

    registro = {
        "msg": "Contacto: usuario@example.com"
    }

    assert detectar_campos_riesgo(registro) != []


def test_detectar_rut_en_mensaje():

    registro = {
        "msg": "RUT de prueba: 12.345.678-5"
    }

    assert detectar_campos_riesgo(registro) != []


def test_detectar_telefono_en_mensaje():

    registro = {
        "msg": "Telefono de prueba: +56 9 0000 0000"
    }

    assert detectar_campos_riesgo(registro) != []


# ============================================================
# 5. PREVENCION DE FALSOS POSITIVOS
# ============================================================

def test_tarifas_numericas():

    registro = {
        "tarifas_usd_por_millon": {
            "entrada": 0.25,
            "salida": 1.50
        }
    }

    assert detectar_campos_riesgo(registro) == []


def test_metricas_de_consumo():

    registro = {
        "tokens_entrada": 350,
        "tokens_salida": 120,
        "tokens_totales": 470,
        "costo_estimado_usd": 0.001,
        "tiempo_total_ms": 1250.50
    }

    assert detectar_campos_riesgo(registro) == []


# ============================================================
# 6. NORMALIZACION DE CAMPOS
# ============================================================

@pytest.mark.parametrize(
    "clave",
    [
        "email",
        "EMAIL",
        "Email"
    ]
)
def test_campos_mayusculas_minusculas(clave):

    registro = {
        clave: "usuario@example.com"
    }

    assert "email" in detectar_campos_riesgo(
        registro
    )
