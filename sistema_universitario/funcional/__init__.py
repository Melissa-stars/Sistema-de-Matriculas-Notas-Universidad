"""Módulo de programación funcional: funciones puras, HOF, closures y pipelines."""

from sistema_universitario.funcional.calculos import (
    calcular_creditos_inscritos,
    calcular_nota_necesaria_ef,
    calcular_pension_escala_a,
    calcular_pension_escala_b,
    calcular_pension_escala_c,
    calcular_promedio_ponderado_creditos,
    calcular_promedio_vigesimal,
    componer,
    construir_ranking_funcional,
    crear_calculador_ponderado,
    filtrar_por,
    ordenar_por,
    transformar_con,
    tuberia,
)
from sistema_universitario.funcional.reglas_peru import (
    clasificar_orden_merito,
    clasificar_rendimiento,
    determinar_condicion,
    puede_rendir_sustitutorio,
    redondear_nota_peru,
)

__all__ = [
    "redondear_nota_peru",
    "determinar_condicion",
    "clasificar_rendimiento",
    "clasificar_orden_merito",
    "puede_rendir_sustitutorio",
    "crear_calculador_ponderado",
    "calcular_promedio_vigesimal",
    "componer",
    "tuberia",
    "filtrar_por",
    "transformar_con",
    "ordenar_por",
    "calcular_promedio_ponderado_creditos",
    "calcular_creditos_inscritos",
    "calcular_nota_necesaria_ef",
    "calcular_pension_escala_a",
    "calcular_pension_escala_b",
    "calcular_pension_escala_c",
    "construir_ranking_funcional",
]
