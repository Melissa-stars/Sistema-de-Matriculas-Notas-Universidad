"""Módulo de programación lógica: base de hechos, reglas declarativas y motor de inferencia."""

from sistema_universitario.logica.motor_inferencia import (
    BaseConocimiento,
    Hecho,
    ReglaLogica,
    TrazaInferencia,
)
from sistema_universitario.logica.reglas_academicas import (
    construir_base_academica,
    evaluar_situacion_logica_estudiante,
)

__all__ = [
    "Hecho",
    "ReglaLogica",
    "TrazaInferencia",
    "BaseConocimiento",
    "construir_base_academica",
    "evaluar_situacion_logica_estudiante",
]
