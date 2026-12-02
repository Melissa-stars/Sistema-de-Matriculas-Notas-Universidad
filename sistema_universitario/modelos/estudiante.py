"""Modelo de Estudiante universitario adaptado a Perú (Herencia desde Persona)."""

from __future__ import annotations

from typing import Any

from sistema_universitario.config import (
    CARRERA_A_FACULTAD,
    CICLO_MAXIMO,
    CICLO_MINIMO,
    CICLOS_ROMANOS,
    DOMINIO_CORREO,
    SEDES_PERU,
)
from sistema_universitario.modelos.persona import Persona


class Estudiante(Persona):
    """Representa a un estudiante de la Universidad Tecnológica del Perú (UTP)."""

    ESTADOS_VALIDOS = ("Activo", "Observado", "Reserva", "Egresado")

    def __init__(
        self,
        codigo: str,
        dni: str,
        nombres: str,
        apellidos: str,
        carrera: str,
        ciclo: int,
        sede: str = "Lima Centro",
        correo: str = "",
        estado: str = "Activo",
    ) -> None:
        codigo_limpio = str(codigo).strip().upper()
        if not codigo_limpio or len(codigo_limpio) < 6:
            raise ValueError(f"Código UTP inválido: '{codigo}' (ej. U24201001).")
        self._codigo = codigo_limpio

        correo_final = (
            correo.strip().lower()
            if correo
            else f"{codigo_limpio.lower()}@{DOMINIO_CORREO}"
        )
        super().__init__(dni=dni, nombres=nombres, apellidos=apellidos, correo=correo_final)

        self.carrera = carrera
        self.ciclo = ciclo
        self.sede = sede
        self.estado = estado

    @property
    def codigo(self) -> str:
        return self._codigo

    @property
    def carrera(self) -> str:
        return self._carrera

    @carrera.setter
    def carrera(self, valor: str) -> None:
        limpio = " ".join(str(valor).strip().split())
        if limpio not in CARRERA_A_FACULTAD:
            carreras_disponibles = ", ".join(CARRERA_A_FACULTAD.keys())
            raise ValueError(
                f"Carrera '{valor}' no registrada. Opciones válidas: {carreras_disponibles}"
            )
        self._carrera = limpio
        self._facultad = CARRERA_A_FACULTAD[limpio]

    @property
    def facultad(self) -> str:
        return self._facultad

    @property
    def ciclo(self) -> int:
        return self._ciclo

    @ciclo.setter
    def ciclo(self, valor: int) -> None:
        numero = int(valor)
        if not (CICLO_MINIMO <= numero <= CICLO_MAXIMO):
            raise ValueError(f"El ciclo debe estar entre {CICLO_MINIMO} y {CICLO_MAXIMO}.")
        self._ciclo = numero

    @property
    def ciclo_romano(self) -> str:
        return CICLOS_ROMANOS.get(self._ciclo, str(self._ciclo))

    @property
    def sede(self) -> str:
        return self._sede

    @sede.setter
    def sede(self, valor: str) -> None:
        texto = " ".join(str(valor).strip().split())
        mapa_sedes = {s.lower(): s for s in SEDES_PERU}
        if texto.lower() not in mapa_sedes:
            raise ValueError(f"Campus UTP '{valor}' no válido. Campus disponibles: {', '.join(SEDES_PERU)}")
        self._sede = mapa_sedes[texto.lower()]

    @property
    def estado(self) -> str:
        return self._estado

    @estado.setter
    def estado(self, valor: str) -> None:
        limpio = str(valor).strip().title()
        if limpio not in self.ESTADOS_VALIDOS:
            raise ValueError(f"Estado '{valor}' inválido. Permitidos: {', '.join(self.ESTADOS_VALIDOS)}")
        self._estado = limpio

    def obtener_perfil(self) -> str:
        return (
            f"[{self.codigo}] {self.nombre_completo} | DNI: {self.dni} | "
            f"{self.carrera} (Ciclo {self.ciclo_romano}) - Sede {self.sede}"
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "codigo_estudiante": self.codigo,
            "dni": self.dni,
            "nombres": self.nombres,
            "apellidos": self.apellidos,
            "carrera": self.carrera,
            "facultad": self.facultad,
            "ciclo": self.ciclo,
            "sede": self.sede,
            "correo": self.correo,
            "estado": self.estado,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Estudiante:
        return cls(
            codigo=str(data["codigo_estudiante"]),
            dni=str(data["dni"]).zfill(8),
            nombres=str(data["nombres"]),
            apellidos=str(data["apellidos"]),
            carrera=str(data["carrera"]),
            ciclo=int(data["ciclo"]),
            sede=str(data.get("sede", "Lima Centro")),
            correo=str(data.get("correo", "")),
            estado=str(data.get("estado", "Activo")),
        )

    def __repr__(self) -> str:
        return f"Estudiante(codigo={self.codigo!r}, nombre={self.nombre_completo!r}, carrera={self.carrera!r})"
