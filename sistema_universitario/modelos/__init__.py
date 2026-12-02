"""Modelos de dominio del sistema universitario (POO + Dataclasses Inmutables)."""

from sistema_universitario.modelos.curso import Curso
from sistema_universitario.modelos.estudiante import Estudiante
from sistema_universitario.modelos.matricula import Evaluacion, Matricula
from sistema_universitario.modelos.persona import Persona

__all__ = ["Persona", "Estudiante", "Curso", "Evaluacion", "Matricula"]
