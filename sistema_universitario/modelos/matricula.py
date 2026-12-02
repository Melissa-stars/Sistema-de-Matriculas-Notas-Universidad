"""Modelos inmutables de Evaluación y Matrícula (Integración POO + Funcional)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date
from typing import Any

from sistema_universitario.config import NOTA_MAXIMA, NOTA_MINIMA


def _validar_nota_opcional(valor: float | None, etiqueta: str) -> float | None:
    if valor is None:
        return None
    numero = round(float(valor), 2)
    if not (NOTA_MINIMA <= numero <= NOTA_MAXIMA):
        raise ValueError(
            f"Nota {etiqueta} fuera de la escala vigesimal peruana [0 - 20]: {numero}"
        )
    return numero


@dataclass(frozen=True)
class Evaluacion:
    """Registro inmutable de evaluaciones vigesimales (0-20) de una matrícula.

    - ``ec``: Evaluación Continua (40%)
    - ``ep``: Examen Parcial (30%)
    - ``ef``: Examen Final (30%)
    - ``sustitutorio``: Examen Sustitutorio opcional (reemplaza la menor nota entre EP y EF)
    """

    ec: float | None = None
    ep: float | None = None
    ef: float | None = None
    sustitutorio: float | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "ec", _validar_nota_opcional(self.ec, "EC"))
        object.__setattr__(self, "ep", _validar_nota_opcional(self.ep, "EP"))
        object.__setattr__(self, "ef", _validar_nota_opcional(self.ef, "EF"))
        object.__setattr__(self, "sustitutorio", _validar_nota_opcional(self.sustitutorio, "Sustitutorio"))

    @property
    def esta_completa(self) -> bool:
        """Indica si ya cuenta con las tres evaluaciones regulares (EC, EP y EF)."""
        return self.ec is not None and self.ep is not None and self.ef is not None

    def con_notas(
        self,
        ec: float | None = None,
        ep: float | None = None,
        ef: float | None = None,
        sustitutorio: float | None = None,
    ) -> Evaluacion:
        """Retorna una nueva instancia inmutable con las notas actualizadas."""
        return replace(
            self,
            ec=self.ec if ec is None else ec,
            ep=self.ep if ep is None else ep,
            ef=self.ef if ef is None else ef,
            sustitutorio=self.sustitutorio if sustitutorio is None else sustitutorio,
        )


@dataclass(frozen=True)
class Matricula:
    """Registro inmutable de matrícula de un estudiante en un curso y periodo académico."""

    id_matricula: str
    codigo_estudiante: str
    codigo_curso: str
    periodo: str
    evaluacion: Evaluacion = Evaluacion()
    estado_matricula: str = "Matriculado"
    fecha_matricula: str = ""

    ESTADOS_VALIDOS = ("Matriculado", "Retirado")

    def __post_init__(self) -> None:
        object.__setattr__(self, "id_matricula", str(self.id_matricula).strip().upper())
        object.__setattr__(self, "codigo_estudiante", str(self.codigo_estudiante).strip().upper())
        object.__setattr__(self, "codigo_curso", str(self.codigo_curso).strip().upper())
        object.__setattr__(self, "periodo", str(self.periodo).strip().upper())

        estado = str(self.estado_matricula).strip().title()
        if estado not in self.ESTADOS_VALIDOS:
            raise ValueError(f"Estado de matrícula inválido: '{estado}'.")
        object.__setattr__(self, "estado_matricula", estado)

        fecha = str(self.fecha_matricula).strip() if self.fecha_matricula else date.today().isoformat()
        object.__setattr__(self, "fecha_matricula", fecha)

    def con_evaluacion(self, nueva_evaluacion: Evaluacion) -> Matricula:
        """Transformación pura: produce una nueva Matricula con la evaluación actualizada."""
        return replace(self, evaluacion=nueva_evaluacion)

    def como_retirada(self) -> Matricula:
        """Transformación pura: produce una nueva Matricula en estado 'Retirado'."""
        return replace(self, estado_matricula="Retirado")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id_matricula": self.id_matricula,
            "codigo_estudiante": self.codigo_estudiante,
            "codigo_curso": self.codigo_curso,
            "periodo": self.periodo,
            "ec": "" if self.evaluacion.ec is None else self.evaluacion.ec,
            "ep": "" if self.evaluacion.ep is None else self.evaluacion.ep,
            "ef": "" if self.evaluacion.ef is None else self.evaluacion.ef,
            "sustitutorio": "" if self.evaluacion.sustitutorio is None else self.evaluacion.sustitutorio,
            "estado_matricula": self.estado_matricula,
            "fecha_matricula": self.fecha_matricula,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Matricula:
        def _parse_float(valor: Any) -> float | None:
            if valor is None:
                return None
            texto = str(valor).strip()
            if not texto or texto.lower() in {"nan", "none", "null", "nsp"}:
                return None
            return float(texto)

        evaluacion = Evaluacion(
            ec=_parse_float(data.get("ec")),
            ep=_parse_float(data.get("ep")),
            ef=_parse_float(data.get("ef")),
            sustitutorio=_parse_float(data.get("sustitutorio")),
        )
        return cls(
            id_matricula=str(data["id_matricula"]),
            codigo_estudiante=str(data["codigo_estudiante"]),
            codigo_curso=str(data["codigo_curso"]),
            periodo=str(data["periodo"]),
            evaluacion=evaluacion,
            estado_matricula=str(data.get("estado_matricula", "Matriculado")),
            fecha_matricula=str(data.get("fecha_matricula", "")),
        )
