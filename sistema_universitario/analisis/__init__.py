"""Módulo de limpieza, transformación y análisis estadístico con pandas y numpy."""

from sistema_universitario.analisis.estadisticas import AnalizadorAcademico
from sistema_universitario.analisis.limpieza import (
    ResultadoLimpieza,
    construir_dataset_integrado,
    limpiar_datos_matriculas,
)

__all__ = [
    "ResultadoLimpieza",
    "limpiar_datos_matriculas",
    "construir_dataset_integrado",
    "AnalizadorAcademico",
]
