"""Funciones puras, de orden superior (HOF), closures, composición y pipelines."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping
from functools import partial, reduce
from typing import Any, TypeVar

from sistema_universitario.config import (
    COSTO_POR_CREDITO_SOLES,
    NOTA_MAXIMA,
    NOTA_MINIMA,
    PESOS_EVALUACION,
)
from sistema_universitario.funcional.reglas_peru import (
    clasificar_orden_merito,
    clasificar_rendimiento,
    determinar_condicion,
    redondear_nota_peru,
)
from sistema_universitario.modelos.curso import Curso
from sistema_universitario.modelos.estudiante import Estudiante
from sistema_universitario.modelos.matricula import Evaluacion, Matricula

T = TypeVar("T")
R = TypeVar("R")


def componer(*funciones: Callable[[Any], Any]) -> Callable[[Any], Any]:
    """Compone funciones de derecha a izquierda: componer(f, g)(x) == f(g(x))."""
    if not funciones:
        return lambda x: x
    return reduce(lambda f, g: lambda x: f(g(x)), funciones)


def tuberia(valor: Any, *funciones: Callable[[Any], Any]) -> Any:
    """Ejecuta un pipeline funcional de izquierda a derecha aplicando cada transformación."""
    return reduce(lambda acc, fn: fn(acc), funciones, valor)


def filtrar_por(predicado: Callable[[T], bool]) -> Callable[[Iterable[T]], list[T]]:
    """Función de orden superior currificada sobre ``filter``."""
    return lambda coleccion: list(filter(predicado, coleccion))


def transformar_con(funcion: Callable[[T], R]) -> Callable[[Iterable[T]], list[R]]:
    """Función de orden superior currificada sobre ``map``."""
    return lambda coleccion: list(map(funcion, coleccion))


def ordenar_por(
    clave: Callable[[T], Any],
    descendente: bool = False,
) -> Callable[[Iterable[T]], list[T]]:
    """Función de orden superior que devuelve un ordenador inmutable (``sorted``)."""
    return lambda coleccion: sorted(coleccion, key=clave, reverse=descendente)


def crear_calculador_ponderado(
    pesos: Mapping[str, float],
) -> Callable[[Evaluacion], float | None]:
    """Closure que crea una función pura de cálculo de nota final vigesimal.

    Si existe examen sustitutorio, reemplaza la menor nota entre EP y EF
    únicamente si el sustitutorio supera dicha calificación.
    """
    suma_pesos = sum(pesos.values())
    if not (0.999 <= suma_pesos <= 1.001):
        raise ValueError(f"Los pesos de evaluación deben sumar 1.0 (actual: {suma_pesos}).")

    peso_ec = float(pesos["ec"])
    peso_ep = float(pesos["ep"])
    peso_ef = float(pesos["ef"])

    def _calcular(evaluacion: Evaluacion) -> float | None:
        if not evaluacion.esta_completa:
            return None
        ec = float(evaluacion.ec)  # type: ignore[arg-type]
        ep = float(evaluacion.ep)  # type: ignore[arg-type]
        ef = float(evaluacion.ef)  # type: ignore[arg-type]

        if evaluacion.sustitutorio is not None:
            sust = float(evaluacion.sustitutorio)
            if ep <= ef and sust > ep:
                ep = sust
            elif ef < ep and sust > ef:
                ef = sust

        promedio = (ec * peso_ec) + (ep * peso_ep) + (ef * peso_ef)
        promedio_acotado = max(NOTA_MINIMA, min(NOTA_MAXIMA, promedio))
        return round(promedio_acotado, 2)

    return _calcular


# Función especializada generada a partir del closure
calcular_promedio_vigesimal: Callable[[Evaluacion], float | None] = crear_calculador_ponderado(
    PESOS_EVALUACION
)


def calcular_nota_necesaria_ef(
    ec: float,
    ep: float,
    nota_objetivo: int = 12,
    pesos: Mapping[str, float] = PESOS_EVALUACION,
) -> float:
    """Calcula de forma pura la nota mínima en el Examen Final (EF) para lograr una nota entera UTP.

    Considera el redondeo a favor (0.5): para obtener una nota entera N,
    basta con alcanzar un promedio decimal de (N - 0.5).
    """
    umbral_decimal = max(NOTA_MINIMA, float(nota_objetivo) - 0.5)
    acumulado = (float(ec) * float(pesos["ec"])) + (float(ep) * float(pesos["ep"]))
    peso_ef = float(pesos["ef"])
    if peso_ef <= 0:
        raise ValueError("El peso del Examen Final debe ser mayor a cero.")
    requerida = (umbral_decimal - acumulado) / peso_ef
    return round(max(NOTA_MINIMA, requerida), 2)


def calcular_pension_ciclo(creditos: int, tarifa_credito: float, descuento: float = 0.0) -> float:
    """Calcula la inversión académica estimada en Soles (S/) de manera pura."""
    bruto = max(0, int(creditos)) * float(tarifa_credito)
    return round(bruto * (1.0 - descuento), 2)


# Aplicación parcial (functools.partial) para escalas de pensiones universitarias en Perú
calcular_pension_escala_a = partial(
    calcular_pension_ciclo, tarifa_credito=COSTO_POR_CREDITO_SOLES, descuento=0.0
)
calcular_pension_escala_b = partial(
    calcular_pension_ciclo, tarifa_credito=COSTO_POR_CREDITO_SOLES, descuento=0.15
)
calcular_pension_escala_c = partial(
    calcular_pension_ciclo, tarifa_credito=COSTO_POR_CREDITO_SOLES, descuento=0.30
)


def calcular_creditos_inscritos(
    matriculas: Iterable[Matricula],
    cursos_por_codigo: Mapping[str, Curso],
) -> int:
    """Suma los créditos de matrículas activas usando filter, map y reduce."""
    activas = filter(
        lambda m: m.estado_matricula == "Matriculado" and m.codigo_curso in cursos_por_codigo,
        matriculas,
    )
    creditos = map(lambda m: cursos_por_codigo[m.codigo_curso].creditos, activas)
    return reduce(lambda acc, cred: acc + cred, creditos, 0)


def calcular_promedio_ponderado_creditos(
    matriculas: Iterable[Matricula],
    cursos_por_codigo: Mapping[str, Curso],
) -> float | None:
    """Calcula el promedio ponderado por créditos (estándar peruano) usando map/filter/reduce.

    Fórmula: sum(nota_redondeada_curso * creditos_curso) / sum(creditos_curso)
    """
    pares_validos = list(
        filter(
            lambda item: item[0] is not None and item[1] > 0,
            map(
                lambda m: (
                    calcular_promedio_vigesimal(m.evaluacion),
                    cursos_por_codigo[m.codigo_curso].creditos,
                ),
                filter(
                    lambda m: m.estado_matricula == "Matriculado"
                    and m.codigo_curso in cursos_por_codigo,
                    matriculas,
                ),
            ),
        )
    )
    if not pares_validos:
        return None

    suma_ponderada, total_creditos = reduce(
        lambda acc, par: (
            acc[0] + (redondear_nota_peru(par[0]) * par[1]),  # type: ignore[arg-type]
            acc[1] + par[1],
        ),
        pares_validos,
        (0.0, 0),
    )
    return round(suma_ponderada / total_creditos, 2) if total_creditos > 0 else None


def construir_ranking_funcional(
    estudiantes: Iterable[Estudiante],
    matriculas: Iterable[Matricula],
    cursos_por_codigo: Mapping[str, Curso],
) -> list[dict[str, Any]]:
    """Construye el cuadro de mérito universitario mediante un pipeline funcional puro."""
    matriculas_por_estudiante: dict[str, list[Matricula]] = defaultdict(list)
    for mat in matriculas:
        matriculas_por_estudiante[mat.codigo_estudiante].append(mat)

    def _resumir_estudiante(est: Estudiante) -> dict[str, Any]:
        mats = matriculas_por_estudiante.get(est.codigo, [])
        promedio = calcular_promedio_ponderado_creditos(mats, cursos_por_codigo)
        creditos = calcular_creditos_inscritos(mats, cursos_por_codigo)
        aprobados = sum(
            1
            for m in mats
            if determinar_condicion(calcular_promedio_vigesimal(m.evaluacion), m.estado_matricula)
            == "Aprobado"
        )
        desaprobados = sum(
            1
            for m in mats
            if determinar_condicion(calcular_promedio_vigesimal(m.evaluacion), m.estado_matricula)
            == "Desaprobado"
        )
        return {
            "codigo": est.codigo,
            "nombre": est.nombre_completo,
            "carrera": est.carrera,
            "facultad": est.facultad,
            "sede": est.sede,
            "ciclo": est.ciclo,
            "creditos": creditos,
            "aprobados": aprobados,
            "desaprobados": desaprobados,
            "promedio_ponderado": promedio,
            "rendimiento": clasificar_rendimiento(promedio) if promedio is not None else "Pendiente",
        }

    # Pipeline funcional: map -> filter -> sorted
    ranking_base: list[dict[str, Any]] = tuberia(
        estudiantes,
        transformar_con(_resumir_estudiante),
        filtrar_por(lambda item: item["promedio_ponderado"] is not None),
        ordenar_por(lambda item: (-item["promedio_ponderado"], -item["creditos"], item["nombre"])),
    )

    total = len(ranking_base)
    return [
        {
            **fila,
            "puesto": idx,
            "merito": clasificar_orden_merito(idx, total),
        }
        for idx, fila in enumerate(ranking_base, start=1)
    ]
