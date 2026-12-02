"""Modelo inmutable de Curso universitario (POO + Funcional)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sistema_universitario.config import CICLO_MAXIMO, CICLO_MINIMO, CICLOS_ROMANOS


@dataclass(frozen=True)
class Curso:
    """Entidad inmutable que representa una asignatura del plan de estudios.

    El uso de ``frozen=True`` garantiza inmutabilidad, facilitando operaciones
    funcionales seguras (map, filter, reduce, diccionarios y pipelines puros).
    """

    codigo: str
    nombre: str
    creditos: int
    ciclo: int
    facultad: str
    docente: str
    prerequisito: str = ""

    def __post_init__(self) -> None:
        codigo_limpio = str(self.codigo).strip().upper()
        if not codigo_limpio:
            raise ValueError("El código del curso no puede estar vacío.")
        object.__setattr__(self, "codigo", codigo_limpio)

        nombre_limpio = " ".join(str(self.nombre).strip().split())
        if not nombre_limpio:
            raise ValueError("El nombre del curso no puede estar vacío.")
        object.__setattr__(self, "nombre", nombre_limpio)

        creditos_int = int(self.creditos)
        if not (1 <= creditos_int <= 6):
            raise ValueError(f"Créditos inválidos ({creditos_int}); deben estar entre 1 y 6.")
        object.__setattr__(self, "creditos", creditos_int)

        ciclo_int = int(self.ciclo)
        if not (CICLO_MINIMO <= ciclo_int <= CICLO_MAXIMO):
            raise ValueError(f"Ciclo inválido ({ciclo_int}); debe estar entre {CICLO_MINIMO} y {CICLO_MAXIMO}.")
        object.__setattr__(self, "ciclo", ciclo_int)

        object.__setattr__(self, "facultad", " ".join(str(self.facultad).strip().split()))
        object.__setattr__(self, "docente", " ".join(str(self.docente).strip().split()))
        object.__setattr__(self, "prerequisito", str(self.prerequisito or "").strip().upper())

    @property
    def ciclo_romano(self) -> str:
        return CICLOS_ROMANOS.get(self.ciclo, str(self.ciclo))

    def to_dict(self) -> dict[str, Any]:
        return {
            "codigo_curso": self.codigo,
            "nombre_curso": self.nombre,
            "creditos": self.creditos,
            "ciclo": self.ciclo,
            "facultad": self.facultad,
            "docente": self.docente,
            "prerequisito": self.prerequisito,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Curso:
        prereq = data.get("prerequisito", "")
        if prereq is None or str(prereq).lower() == "nan":
            prereq = ""
        return cls(
            codigo=str(data["codigo_curso"]),
            nombre=str(data["nombre_curso"]),
            creditos=int(data["creditos"]),
            ciclo=int(data["ciclo"]),
            facultad=str(data["facultad"]),
            docente=str(data["docente"]),
            prerequisito=str(prereq),
        )
