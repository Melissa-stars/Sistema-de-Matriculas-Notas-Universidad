"""Reglas académicas de la Universidad Tecnológica del Perú (UTP) como funciones puras."""

from __future__ import annotations

import math

from sistema_universitario.config import (
    NOTA_MAXIMA,
    NOTA_MINIMA,
    NOTA_MINIMA_APROBATORIA,
    NOTA_MINIMA_SUSTITUTORIO,
    UMBRAL_REDONDEO_APROBACION,
)
from sistema_universitario.modelos.matricula import Evaluacion


def redondear_nota_peru(nota: float) -> int:
    """Aplica el redondeo del Reglamento de Estudios UTP (medio punto 0.5 a favor).

    En la UTP la nota mínima aprobatoria es 12 y 0.5 redondea al entero superior
    (ej. 11.5 -> 12 Aprobado; a diferencia de ``round()`` de Python).
    """
    acotada = max(NOTA_MINIMA, min(NOTA_MAXIMA, float(nota)))
    return int(math.floor(acotada + 0.5))


def determinar_condicion(nota_final: float | None, estado_matricula: str = "Matriculado") -> str:
    """Determina la condición académica de una asignatura según reglamento UTP."""
    if estado_matricula == "Retirado":
        return "Retirado"
    if nota_final is None:
        return "Pendiente"
    nota_entera = redondear_nota_peru(nota_final)
    return "Aprobado" if nota_entera >= NOTA_MINIMA_APROBATORIA else "Desaprobado"


def clasificar_rendimiento(promedio: float) -> str:
    """Clasifica el promedio vigesimal UTP en niveles cualitativos académicos."""
    if promedio >= 18.0:
        return "Excelente"
    if promedio >= 16.0:
        return "Sobresaliente"
    if promedio >= 14.0:
        return "Bueno"
    if promedio >= UMBRAL_REDONDEO_APROBACION:
        return "Regular"
    return "En Riesgo"


def clasificar_orden_merito(posicion: int, total_estudiantes: int) -> str:
    """Determina el mérito académico peruano (Décimo, Quinto, Tercio o Medio Superior)."""
    if total_estudiantes <= 0 or posicion <= 0:
        return "Sin clasificar"
    proporcion = posicion / total_estudiantes
    if proporcion <= 0.10:
        return "Décimo Superior"
    if proporcion <= 0.20:
        return "Quinto Superior"
    if proporcion <= (1.0 / 3.0):
        return "Tercio Superior"
    if proporcion <= 0.50:
        return "Medio Superior"
    return "Regular"


def puede_rendir_sustitutorio(evaluacion: Evaluacion, nota_regular: float | None) -> bool:
    """Verifica si el estudiante cumple condiciones para rendir examen sustitutorio.

    Reglamento peruano referencial: debe tener evaluaciones completas (EC, EP, EF)
    y promedio regular >= 7.0 (no aplica si abandonó el curso).
    """
    if not evaluacion.esta_completa or nota_regular is None:
        return False
    return nota_regular >= NOTA_MINIMA_SUSTITUTORIO
