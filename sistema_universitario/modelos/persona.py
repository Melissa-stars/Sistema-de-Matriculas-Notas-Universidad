"""Clase base abstracta Persona (Paradigma Orientado a Objetos)."""

from __future__ import annotations

from abc import ABC, abstractmethod
import re


_PATRON_DNI = re.compile(r"^\d{8}$")


class Persona(ABC):
    """Entidad base abstracta para personas dentro de la comunidad universitaria.

    Aplica encapsulación y validación estricta de identidad peruana (DNI de 8 dígitos).
    """

    def __init__(self, dni: str, nombres: str, apellidos: str, correo: str = "") -> None:
        self.dni = dni
        self.nombres = nombres
        self.apellidos = apellidos
        self._correo = correo.strip().lower()

    @property
    def dni(self) -> str:
        """Retorna el Documento Nacional de Identidad (8 dígitos)."""
        return self._dni

    @dni.setter
    def dni(self, valor: str) -> None:
        limpio = str(valor).strip()
        if not _PATRON_DNI.match(limpio):
            raise ValueError(f"DNI inválido '{valor}'. En Perú debe contener exactamente 8 dígitos.")
        self._dni = limpio

    @property
    def nombres(self) -> str:
        return self._nombres

    @nombres.setter
    def nombres(self, valor: str) -> None:
        limpio = " ".join(str(valor).strip().split())
        if not limpio:
            raise ValueError("El campo 'nombres' no puede estar vacío.")
        self._nombres = limpio.title()

    @property
    def apellidos(self) -> str:
        return self._apellidos

    @apellidos.setter
    def apellidos(self, valor: str) -> None:
        limpio = " ".join(str(valor).strip().split())
        if not limpio:
            raise ValueError("El campo 'apellidos' no puede estar vacío.")
        self._apellidos = limpio.title()

    @property
    def correo(self) -> str:
        return self._correo

    @property
    def nombre_completo(self) -> str:
        """Retorna apellidos y nombres en formato académico peruano."""
        return f"{self._apellidos}, {self._nombres}"

    @abstractmethod
    def obtener_perfil(self) -> str:
        """Describe el rol e información clave de la persona."""
