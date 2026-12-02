"""Servicios de persistencia y lógica de gestión académica."""

from sistema_universitario.servicios.gestion_academica import SistemaAcademico
from sistema_universitario.servicios.repositorio import RepositorioCSV

__all__ = ["RepositorioCSV", "SistemaAcademico"]
