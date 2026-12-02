"""Motor de inferencia lógico declarativo (Encadenamiento hacia adelante / Forward Chaining).

Implementa los elementos clásicos del paradigma lógico en Python:
  - Hechos inmutables representados como predicados: ``predicado(arg1, arg2, ...)``.
  - Consultas declarativas con variables libres (``None`` actúa como comodín estilo Prolog).
  - Reglas lógicas declarativas que deducen nuevos hechos hasta alcanzar un punto fijo.
  - Traza de explicabilidad que registra qué regla y premisas dedujeron cada conclusión.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Hecho:
    """Predicado lógico atómico e inmutable: ``predicado(arg_1, ..., arg_n)``."""

    predicado: str
    argumentos: tuple[Any, ...]

    def coincide(self, predicado: str, patron: tuple[Any, ...]) -> bool:
        """Unificación simple: ``None`` en ``patron`` actúa como variable libre."""
        if self.predicado != predicado or len(self.argumentos) != len(patron):
            return False
        return all(p is None or a == p for a, p in zip(self.argumentos, patron))

    def __str__(self) -> str:
        args = ", ".join(str(a) for a in self.argumentos)
        return f"{self.predicado}({args})"


@dataclass(frozen=True)
class TrazaInferencia:
    """Registro explicativo de una deducción generada por una regla lógica."""

    hecho: Hecho
    nombre_regla: str
    justificacion: str


@dataclass(frozen=True)
class ReglaLogica:
    """Regla declarativa de inferencia: SI se cumplen premisas ENTONCES se deducen hechos."""

    nombre: str
    descripcion: str
    evaluar: Callable[[BaseConocimiento], list[tuple[Hecho, str]]]


class BaseConocimiento:
    """Base de hechos y reglas con motor de encadenamiento hacia adelante (Forward Chaining)."""

    def __init__(self) -> None:
        self._hechos: set[Hecho] = set()
        self._reglas: list[ReglaLogica] = []
        self._trazas: dict[Hecho, TrazaInferencia] = {}

    def agregar_hecho(self, predicado: str, *argumentos: Any) -> bool:
        """Inserta un hecho base en la base de conocimiento. Retorna True si es nuevo."""
        hecho = Hecho(predicado=predicado, argumentos=tuple(argumentos))
        if hecho in self._hechos:
            return False
        self._hechos.add(hecho)
        return True

    def agregar_regla(self, regla: ReglaLogica) -> None:
        """Registra una regla lógica declarativa en el motor."""
        self._reglas.append(regla)

    def existe(self, predicado: str, *patron: Any) -> bool:
        """Consulta booleana: verifica si existe al menos un hecho que unifique con el patrón."""
        return any(h.coincide(predicado, patron) for h in self._hechos)

    def consultar(self, predicado: str, *patron: Any) -> list[tuple[Any, ...]]:
        """Consulta declarativa estilo Prolog.

        Ejemplo: ``bc.consultar("requiere", "IS401", None)`` retorna todas las
        tuplas ``("IS401", curso_prereq)`` deducidas por el motor.
        """
        coincidencias = [
            h.argumentos for h in self._hechos if h.coincide(predicado, patron)
        ]
        return sorted(coincidencias, key=lambda tup: tuple(str(x) for x in tup))

    def obtener_traza(self, predicado: str, *argumentos: Any) -> TrazaInferencia | None:
        """Devuelve la regla y explicación que dedujo un hecho específico."""
        return self._trazas.get(Hecho(predicado, tuple(argumentos)))

    def listar_trazas_estudiante(self, codigo_estudiante: str) -> list[TrazaInferencia]:
        """Retorna todas las deducciones lógicas cuya primera variable es el estudiante."""
        cod = codigo_estudiante.strip().upper()
        trazas = [
            traza
            for hecho, traza in self._trazas.items()
            if hecho.argumentos and hecho.argumentos[0] == cod
        ]
        return sorted(trazas, key=lambda t: (t.nombre_regla, str(t.hecho)))

    @property
    def total_hechos(self) -> int:
        return len(self._hechos)

    @property
    def total_reglas(self) -> int:
        return len(self._reglas)

    def inferir(self, max_iteraciones: int = 20) -> int:
        """Ejecuta encadenamiento hacia adelante hasta alcanzar punto fijo lógico.

        Retorna la cantidad total de nuevos hechos deducidos.
        """
        nuevos_totales = 0
        for _ in range(max_iteraciones):
            deducciones_ciclo: list[tuple[Hecho, str, str]] = []
            for regla in self._reglas:
                for hecho, justificacion in regla.evaluar(self):
                    if hecho not in self._hechos:
                        deducciones_ciclo.append((hecho, regla.nombre, justificacion))

            if not deducciones_ciclo:
                break

            hubo_cambios = False
            for hecho, nombre_regla, justificacion in deducciones_ciclo:
                if hecho not in self._hechos:
                    self._hechos.add(hecho)
                    self._trazas[hecho] = TrazaInferencia(
                        hecho=hecho,
                        nombre_regla=nombre_regla,
                        justificacion=justificacion,
                    )
                    nuevos_totales += 1
                    hubo_cambios = True

            if not hubo_cambios:
                break

        return nuevos_totales
