"""Base de reglas lógicas declarativas del Reglamento de Pregrado UTP."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sistema_universitario.config import (
    MAX_CREDITOS_CICLO,
    MIN_CREDITOS_CICLO,
    NOTA_MINIMA_APROBATORIA,
    PERIODO_ACTUAL,
    UMBRAL_REDONDEO_APROBACION,
)
from sistema_universitario.funcional.calculos import (
    calcular_creditos_inscritos,
    calcular_promedio_ponderado_creditos,
    calcular_promedio_vigesimal,
)
from sistema_universitario.funcional.reglas_peru import (
    determinar_condicion,
    puede_rendir_sustitutorio,
)
from sistema_universitario.logica.motor_inferencia import (
    BaseConocimiento,
    Hecho,
    ReglaLogica,
)

if TYPE_CHECKING:
    from sistema_universitario.servicios.gestion_academica import SistemaAcademico


# ==================== DEFINICIÓN DECLARATIVA DE REGLAS UTP ====================

def _regla_prerequisito_directo(bc: BaseConocimiento) -> list[tuple[Hecho, str]]:
    """Si prerequisito(X, Y) entonces requiere(X, Y)."""
    resultados: list[tuple[Hecho, str]] = []
    for curso, prereq in bc.consultar("prerequisito", None, None):
        resultados.append(
            (
                Hecho("requiere", (curso, prereq)),
                f"{curso} exige directamente haber aprobado {prereq}.",
            )
        )
    return resultados


def _regla_prerequisito_transitivo(bc: BaseConocimiento) -> list[tuple[Hecho, str]]:
    """Clausura transitiva (estilo Prolog): requiere(X, Y) ∧ prerequisito(Y, Z) => requiere(X, Z)."""
    resultados: list[tuple[Hecho, str]] = []
    for curso, intermedio in bc.consultar("requiere", None, None):
        for _, base in bc.consultar("prerequisito", intermedio, None):
            if base != curso:
                resultados.append(
                    (
                        Hecho("requiere", (curso, base)),
                        f"{curso} requiere {base} de forma indirecta a través de {intermedio}.",
                    )
                )
    return resultados


def _regla_condicion_matricula(bc: BaseConocimiento) -> list[tuple[Hecho, str]]:
    """Clasifica alumno regular (12-24 cr.) o carga mínima (< 12 cr.) según reglamento UTP."""
    resultados: list[tuple[Hecho, str]] = []
    for est, cred in bc.consultar("creditos_inscritos", None, None):
        if MIN_CREDITOS_CICLO <= cred <= MAX_CREDITOS_CICLO:
            resultados.append(
                (
                    Hecho("alumno_regular", (est,)),
                    f"Cuenta con {cred} créditos activos (rango regular UTP: {MIN_CREDITOS_CICLO} a {MAX_CREDITOS_CICLO}).",
                )
            )
        elif cred < MIN_CREDITOS_CICLO:
            resultados.append(
                (
                    Hecho("carga_minima", (est,)),
                    f"Cuenta con {cred} créditos activos (inferior al mínimo regular de {MIN_CREDITOS_CICLO} créditos).",
                )
            )
    return resultados


def _regla_habilitacion_cursos(bc: BaseConocimiento) -> list[tuple[Hecho, str]]:
    """Deduce qué cursos puede matricular un estudiante y cuáles tienen prerequisito pendiente."""
    resultados: list[tuple[Hecho, str]] = []
    estudiantes = [e for (e,) in bc.consultar("estudiante", None)]
    cursos = [c for (c,) in bc.consultar("curso", None)]

    for est in estudiantes:
        for curso in cursos:
            if bc.existe("matriculado", est, curso) or bc.existe("aprobado", est, curso):
                continue

            prereqs_directos = [p for _, p in bc.consultar("prerequisito", curso, None)]
            faltantes = [p for p in prereqs_directos if not bc.existe("aprobado", est, p)]

            if not faltantes:
                resultados.append(
                    (
                        Hecho("apto_para_matricular", (est, curso)),
                        f"Cumple prerequisitos para llevar {curso}.",
                    )
                )
            else:
                for p in faltantes:
                    resultados.append(
                        (
                            Hecho("prerequisito_pendiente", (est, curso, p)),
                            f"Para matricular {curso} debe aprobar previamente {p}.",
                        )
                    )
    return resultados


def _regla_derecho_sustitutorio(bc: BaseConocimiento) -> list[tuple[Hecho, str]]:
    """Deduce derecho a Examen Sustitutorio si desaprobó pero alcanzó promedio >= 7.0."""
    resultados: list[tuple[Hecho, str]] = []
    for est, curso in bc.consultar("desaprobado", None, None):
        if bc.existe("candidato_sustitutorio", est, curso):
            resultados.append(
                (
                    Hecho("derecho_sustitutorio", (est, curso)),
                    f"Desaprobó {curso} pero cumple nota mínima (>= 7.0) para rendir Examen Sustitutorio.",
                )
            )
    return resultados


def _regla_elegible_beca_excelencia(bc: BaseConocimiento) -> list[tuple[Hecho, str]]:
    """Deduce elegibilidad a Beca de Excelencia UTP por mérito, regularidad y cero desaprobados."""
    resultados: list[tuple[Hecho, str]] = []
    for (est,) in bc.consultar("alumno_regular", None):
        if bc.existe("desaprobado", est, None):
            continue
        proms = bc.consultar("promedio_ponderado", est, None)
        meritos = bc.consultar("merito_academico", est, None)
        if not proms or not meritos:
            continue
        prom = float(proms[0][1])
        merito = str(meritos[0][1])
        if prom >= 16.0 and merito in {"Décimo Superior", "Quinto Superior"}:
            resultados.append(
                (
                    Hecho("elegible_beca_excelencia", (est,)),
                    f"Es alumno regular, pertenece al {merito}, tiene promedio {prom:.2f} (>= 16.0) y 0 cursos desaprobados.",
                )
            )
    return resultados


def _regla_cuadro_honor(bc: BaseConocimiento) -> list[tuple[Hecho, str]]:
    """Deduce inclusión en Cuadro de Honor UTP (Tercio/Quinto/Décimo Superior sin desaprobados)."""
    resultados: list[tuple[Hecho, str]] = []
    for (est,) in bc.consultar("alumno_regular", None):
        if bc.existe("desaprobado", est, None):
            continue
        meritos = bc.consultar("merito_academico", est, None)
        if not meritos:
            continue
        merito = str(meritos[0][1])
        if merito in {"Décimo Superior", "Quinto Superior", "Tercio Superior"}:
            resultados.append(
                (
                    Hecho("cuadro_honor_utp", (est,)),
                    f"Pertenece al {merito} como alumno regular y mantiene todas sus asignaturas aprobadas.",
                )
            )
    return resultados


def _regla_alerta_sae(bc: BaseConocimiento) -> list[tuple[Hecho, str]]:
    """Deduce activación de Tutoría Preventiva SAE por promedio < 12 o >= 2 desaprobados."""
    resultados: list[tuple[Hecho, str]] = []
    for est, prom in bc.consultar("promedio_ponderado", None, None):
        desaprobados = bc.consultar("desaprobado", est, None)
        if float(prom) < NOTA_MINIMA_APROBATORIA or len(desaprobados) >= 2:
            motivos = []
            if float(prom) < NOTA_MINIMA_APROBATORIA:
                motivos.append(f"promedio ponderado {float(prom):.2f} (< {NOTA_MINIMA_APROBATORIA})")
            if len(desaprobados) >= 2:
                motivos.append(f"{len(desaprobados)} cursos desaprobados")
            resultados.append(
                (
                    Hecho("requiere_tutoria_sae", (est,)),
                    "Se activa seguimiento SAE por: " + " y ".join(motivos) + ".",
                )
            )
    return resultados


def _regla_adelanto_cursos(bc: BaseConocimiento) -> list[tuple[Hecho, str]]:
    """Deduce recomendación de adelanto de curso si mantiene alto desempeño y créditos libres."""
    resultados: list[tuple[Hecho, str]] = []
    for (est,) in bc.consultar("alumno_regular", None):
        if bc.existe("desaprobado", est, None):
            continue
        proms = bc.consultar("promedio_ponderado", est, None)
        creds = bc.consultar("creditos_inscritos", est, None)
        if not proms or not creds:
            continue
        prom = float(proms[0][1])
        cred = int(creds[0][1])
        if prom >= 15.0 and cred <= (MAX_CREDITOS_CICLO - 4):
            resultados.append(
                (
                    Hecho("apto_adelantar_curso", (est,)),
                    f"Tiene promedio sobresaliente ({prom:.2f}) y {MAX_CREDITOS_CICLO - cred} créditos disponibles.",
                )
            )
    return resultados


REGLAS_UTP: tuple[ReglaLogica, ...] = (
    ReglaLogica("R1_PREREQUISITO_DIRECTO", "Relación directa de prerequisito entre cursos", _regla_prerequisito_directo),
    ReglaLogica("R2_PREREQUISITO_TRANSITIVO", "Clausura transitiva de cadena de prerequisitos", _regla_prerequisito_transitivo),
    ReglaLogica("R3_CONDICION_MATRICULA_UTP", "Determinación de alumno regular (12-24 cr.) o carga mínima", _regla_condicion_matricula),
    ReglaLogica("R4_HABILITACION_CURSOS", "Evaluación de cursos habilitados vs. bloqueados por prerequisito", _regla_habilitacion_cursos),
    ReglaLogica("R5_DERECHO_SUSTITUTORIO", "Elegibilidad reglamentaria a Examen Sustitutorio", _regla_derecho_sustitutorio),
    ReglaLogica("R6_BECA_EXCELENCIA_UTP", "Elegibilidad a Beca de Excelencia Académica UTP", _regla_elegible_beca_excelencia),
    ReglaLogica("R7_CUADRO_HONOR_UTP", "Reconocimiento de Cuadro de Honor (Tercio/Quinto/Décimo)", _regla_cuadro_honor),
    ReglaLogica("R8_ALERTA_TUTORIA_SAE", "Activación de Alerta Preventiva y Tutoría SAE", _regla_alerta_sae),
    ReglaLogica("R9_ADELANTO_ASIGNATURA", "Recomendación de adelanto de curso por buen rendimiento", _regla_adelanto_cursos),
)


def construir_base_academica(
    sistema: SistemaAcademico,
    periodo: str = PERIODO_ACTUAL,
) -> BaseConocimiento:
    """Puebla la BaseConocimiento con hechos actuales del sistema y ejecuta la inferencia lógica."""
    bc = BaseConocimiento()
    cursos_map = {c.codigo: c for c in sistema.cursos}

    # 1. Hechos base de cursos y relaciones de prerequisito
    for curso in sistema.cursos:
        bc.agregar_hecho("curso", curso.codigo)
        if curso.prerequisito:
            bc.agregar_hecho("prerequisito", curso.codigo, curso.prerequisito)

    # 2. Hechos base de mérito académico (proveniente del ranking funcional)
    ranking = sistema.obtener_ranking_funcional()
    merito_por_codigo = {fila["codigo"]: fila["merito"] for fila in ranking}

    # 3. Hechos base de estudiantes, matrículas y resultados evaluativos
    for est in sistema.estudiantes:
        bc.agregar_hecho("estudiante", est.codigo)
        mats = sistema.obtener_matriculas_estudiante(est.codigo, periodo=periodo)
        creditos = calcular_creditos_inscritos(mats, cursos_map)
        bc.agregar_hecho("creditos_inscritos", est.codigo, creditos)

        prom_pond = calcular_promedio_ponderado_creditos(mats, cursos_map)
        if prom_pond is not None:
            bc.agregar_hecho("promedio_ponderado", est.codigo, prom_pond)

        if est.codigo in merito_por_codigo:
            bc.agregar_hecho("merito_academico", est.codigo, merito_por_codigo[est.codigo])

        for mat in mats:
            if mat.estado_matricula == "Matriculado":
                bc.agregar_hecho("matriculado", est.codigo, mat.codigo_curso)

            nota = calcular_promedio_vigesimal(mat.evaluacion)
            cond = determinar_condicion(nota, mat.estado_matricula)
            if cond == "Aprobado":
                bc.agregar_hecho("aprobado", est.codigo, mat.codigo_curso)
            elif cond == "Desaprobado":
                bc.agregar_hecho("desaprobado", est.codigo, mat.codigo_curso)
                if puede_rendir_sustitutorio(mat.evaluacion, nota) and (
                    nota is not None and nota < UMBRAL_REDONDEO_APROBACION
                ):
                    bc.agregar_hecho("candidato_sustitutorio", est.codigo, mat.codigo_curso)

    # 4. Cargar reglas declarativas y ejecutar encadenamiento hacia adelante
    for regla in REGLAS_UTP:
        bc.agregar_regla(regla)
    bc.inferir()
    return bc


def evaluar_situacion_logica_estudiante(
    sistema: SistemaAcademico,
    codigo_estudiante: str,
    periodo: str = PERIODO_ACTUAL,
) -> dict[str, Any]:
    """Evalúa y explica mediante inferencia lógica la situación integral de un estudiante UTP."""
    cod = codigo_estudiante.strip().upper()
    bc = construir_base_academica(sistema, periodo=periodo)
    cursos_map = {c.codigo: c for c in sistema.cursos}

    etiquetas_dictamen = {
        "alumno_regular": "Alumno Regular UTP",
        "carga_minima": "Matrícula con Carga Mínima",
        "elegible_beca_excelencia": "Elegible a Beca de Excelencia UTP",
        "cuadro_honor_utp": "Incluido en Cuadro de Honor UTP",
        "apto_adelantar_curso": "Apto para Adelantar Asignatura",
        "requiere_tutoria_sae": "Alerta Preventiva — Tutoría SAE",
    }

    dictamenes: list[dict[str, str]] = []
    for pred, etiqueta in etiquetas_dictamen.items():
        if bc.existe(pred, cod):
            traza = bc.obtener_traza(pred, cod)
            dictamenes.append(
                {
                    "predicado": pred,
                    "titulo": etiqueta,
                    "regla": traza.nombre_regla if traza else "-",
                    "justificacion": traza.justificacion if traza else "",
                }
            )

    sustitutorios = []
    for _, cod_curso in bc.consultar("derecho_sustitutorio", cod, None):
        traza = bc.obtener_traza("derecho_sustitutorio", cod, cod_curso)
        curso = cursos_map.get(cod_curso)
        sustitutorios.append(
            {
                "codigo_curso": cod_curso,
                "nombre_curso": curso.nombre if curso else cod_curso,
                "regla": traza.nombre_regla if traza else "R5_DERECHO_SUSTITUTORIO",
                "justificacion": traza.justificacion if traza else "",
            }
        )

    habilitados = [c for _, c in bc.consultar("apto_para_matricular", cod, None)]
    bloqueados: dict[str, dict[str, Any]] = {}
    for _, cod_curso, faltante in bc.consultar("prerequisito_pendiente", cod, None, None):
        cadena_completa = [p for _, p in bc.consultar("requiere", cod_curso, None)]
        bloqueados[cod_curso] = {
            "prerequisito_directo": faltante,
            "cadena_prerequisitos": cadena_completa,
        }

    return {
        "codigo_estudiante": cod,
        "total_hechos": bc.total_hechos,
        "total_reglas": bc.total_reglas,
        "dictamenes": dictamenes,
        "sustitutorios": sustitutorios,
        "cursos_habilitados": habilitados,
        "cursos_bloqueados": bloqueados,
        "base_conocimiento": bc,
    }
