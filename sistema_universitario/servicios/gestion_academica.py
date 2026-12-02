"""Servicio principal de gestión académica (Integración POO + Programación Funcional)."""

from __future__ import annotations

from datetime import date
from typing import Any

from sistema_universitario.config import MAX_CREDITOS_CICLO, PERIODO_ACTUAL
from sistema_universitario.funcional.calculos import (
    calcular_creditos_inscritos,
    calcular_pension_escala_a,
    calcular_pension_escala_b,
    calcular_pension_escala_c,
    calcular_promedio_ponderado_creditos,
    calcular_promedio_vigesimal,
    construir_ranking_funcional,
    filtrar_por,
    ordenar_por,
    tuberia,
)
from sistema_universitario.funcional.reglas_peru import (
    clasificar_rendimiento,
    determinar_condicion,
    puede_rendir_sustitutorio,
    redondear_nota_peru,
)
from sistema_universitario.modelos.curso import Curso
from sistema_universitario.modelos.estudiante import Estudiante
from sistema_universitario.modelos.matricula import Evaluacion, Matricula
from sistema_universitario.servicios.repositorio import RepositorioCSV


class SistemaAcademico:
    """Fachada orientada a objetos que coordina matrículas, notas y consultas funcionales."""

    def __init__(self, repositorio: RepositorioCSV | None = None) -> None:
        self.repositorio = repositorio or RepositorioCSV()
        self.repositorio.inicializar_si_vacio()

        self._estudiantes: dict[str, Estudiante] = {
            e.codigo: e for e in self.repositorio.cargar_estudiantes()
        }
        self._cursos: dict[str, Curso] = {
            c.codigo: c for c in self.repositorio.cargar_cursos()
        }
        self._matriculas: dict[str, Matricula] = {
            m.id_matricula: m for m in self.repositorio.cargar_matriculas()
        }

    # --- Propiedades de solo lectura ---
    @property
    def estudiantes(self) -> list[Estudiante]:
        return ordenar_por(lambda e: e.codigo)(self._estudiantes.values())

    @property
    def cursos(self) -> list[Curso]:
        return ordenar_por(lambda c: (c.facultad, c.ciclo, c.codigo))(self._cursos.values())

    @property
    def matriculas(self) -> list[Matricula]:
        return ordenar_por(lambda m: m.id_matricula)(self._matriculas.values())

    def guardar_todo(self) -> None:
        """Persiste todos los registros actuales en los archivos CSV."""
        self.repositorio.guardar_estudiantes(self.estudiantes)
        self.repositorio.guardar_cursos(self.cursos)
        self.repositorio.guardar_matriculas(self.matriculas)

    # --- Gestión de Estudiantes ---
    def generar_codigo_estudiante(self) -> str:
        anio_corto = date.today().year % 100
        prefijo = f"U{anio_corto:02d}201"
        correlativos = [
            int(cod[-3:])
            for cod in self._estudiantes
            if cod.startswith(prefijo) and cod[-3:].isdigit()
        ]
        siguiente = max(correlativos, default=0) + 1
        return f"{prefijo}{siguiente:03d}"

    def registrar_estudiante(
        self,
        dni: str,
        nombres: str,
        apellidos: str,
        carrera: str,
        ciclo: int,
        sede: str = "Lima Centro",
        codigo: str = "",
        correo: str = "",
    ) -> Estudiante:
        codigo_final = codigo.strip().upper() if codigo else self.generar_codigo_estudiante()
        if codigo_final in self._estudiantes:
            raise ValueError(f"Ya existe un estudiante con el código '{codigo_final}'.")
        if any(e.dni == dni.strip() for e in self._estudiantes.values()):
            raise ValueError(f"Ya existe un estudiante registrado con el DNI '{dni}'.")

        estudiante = Estudiante(
            codigo=codigo_final,
            dni=dni,
            nombres=nombres,
            apellidos=apellidos,
            carrera=carrera,
            ciclo=ciclo,
            sede=sede,
            correo=correo,
        )
        self._estudiantes[estudiante.codigo] = estudiante
        self.repositorio.guardar_estudiantes(self.estudiantes)
        return estudiante

    def actualizar_estudiante(
        self,
        codigo: str,
        dni: str | None = None,
        nombres: str | None = None,
        apellidos: str | None = None,
        carrera: str | None = None,
        ciclo: int | None = None,
        sede: str | None = None,
    ) -> Estudiante:
        """Actualiza los datos personales/académicos de un estudiante existente y guarda en CSV."""
        est = self.obtener_estudiante(codigo)
        if not est:
            raise ValueError(f"Estudiante '{codigo}' no encontrado.")

        if dni is not None:
            dni_limpio = dni.strip()
            if dni_limpio != est.dni and any(
                e.dni == dni_limpio and e.codigo != est.codigo
                for e in self._estudiantes.values()
            ):
                raise ValueError(f"Ya existe otro estudiante registrado con el DNI '{dni_limpio}'.")
            est.dni = dni_limpio

        if nombres is not None:
            est.nombres = nombres
        if apellidos is not None:
            est.apellidos = apellidos
        if carrera is not None:
            est.carrera = carrera
        if ciclo is not None:
            est.ciclo = ciclo
        if sede is not None:
            est.sede = sede

        self.repositorio.guardar_estudiantes(self.estudiantes)
        return est

    def obtener_estudiante(self, codigo: str) -> Estudiante | None:
        return self._estudiantes.get(codigo.strip().upper())

    def buscar_estudiantes(
        self,
        termino: str = "",
        carrera: str = "",
        sede: str = "",
        ciclo: int | None = None,
    ) -> list[Estudiante]:
        """Busca estudiantes encadenando predicados puros en un pipeline funcional."""
        q = termino.strip().lower()
        predicados = []

        if q:
            predicados.append(
                filtrar_por(
                    lambda e: q in e.codigo.lower()
                    or q in e.dni
                    or q in e.nombre_completo.lower()
                )
            )
        if carrera:
            c_lower = carrera.strip().lower()
            predicados.append(filtrar_por(lambda e: c_lower in e.carrera.lower()))
        if sede:
            s_lower = sede.strip().lower()
            predicados.append(filtrar_por(lambda e: e.sede.lower() == s_lower))
        if ciclo is not None:
            predicados.append(filtrar_por(lambda e: e.ciclo == ciclo))

        predicados.append(ordenar_por(lambda e: (e.apellidos, e.nombres)))
        return tuberia(self._estudiantes.values(), *predicados)

    # --- Gestión de Cursos ---
    def registrar_curso(
        self,
        codigo: str,
        nombre: str,
        creditos: int,
        ciclo: int,
        facultad: str,
        docente: str,
        prerequisito: str = "",
    ) -> Curso:
        cod = codigo.strip().upper()
        if cod in self._cursos:
            raise ValueError(f"El curso '{cod}' ya está registrado.")
        if prerequisito and prerequisito.strip().upper() not in self._cursos:
            raise ValueError(f"El prerequisito '{prerequisito}' no existe en el catálogo.")

        curso = Curso(
            codigo=cod,
            nombre=nombre,
            creditos=creditos,
            ciclo=ciclo,
            facultad=facultad,
            docente=docente,
            prerequisito=prerequisito,
        )
        self._cursos[curso.codigo] = curso
        self.repositorio.guardar_cursos(self.cursos)
        return curso

    def obtener_curso(self, codigo: str) -> Curso | None:
        return self._cursos.get(codigo.strip().upper())

    # --- Gestión de Matrículas y Notas ---
    def _generar_id_matricula(self) -> str:
        numeros = [
            int(mid.split("-")[1])
            for mid in self._matriculas
            if "-" in mid and mid.split("-")[1].isdigit()
        ]
        return f"MAT-{max(numeros, default=0) + 1:04d}"

    def obtener_matriculas_estudiante(
        self, codigo_estudiante: str, periodo: str | None = None
    ) -> list[Matricula]:
        cod = codigo_estudiante.strip().upper()
        return tuberia(
            self._matriculas.values(),
            filtrar_por(
                lambda m: m.codigo_estudiante == cod
                and (periodo is None or m.periodo == periodo.strip().upper())
            ),
            ordenar_por(lambda m: (m.periodo, m.codigo_curso)),
        )

    def matricular_estudiante(
        self,
        codigo_estudiante: str,
        codigo_curso: str,
        periodo: str = PERIODO_ACTUAL,
    ) -> Matricula:
        est = self.obtener_estudiante(codigo_estudiante)
        if not est:
            raise ValueError(f"Estudiante '{codigo_estudiante}' no encontrado.")

        curso = self.obtener_curso(codigo_curso)
        if not curso:
            raise ValueError(f"Curso '{codigo_curso}' no encontrado.")

        periodo_norm = periodo.strip().upper()
        mats_periodo = self.obtener_matriculas_estudiante(est.codigo, periodo_norm)

        # Validar duplicidad activa en el mismo periodo
        if any(m.codigo_curso == curso.codigo and m.estado_matricula == "Matriculado" for m in mats_periodo):
            raise ValueError(
                f"El estudiante {est.codigo} ya se encuentra matriculado en {curso.codigo} ({periodo_norm})."
            )

        # Validar límite máximo de créditos universitarios en Perú (22 créditos)
        creditos_actuales = calcular_creditos_inscritos(mats_periodo, self._cursos)
        if creditos_actuales + curso.creditos > MAX_CREDITOS_CICLO:
            raise ValueError(
                f"Excede el límite máximo de {MAX_CREDITOS_CICLO} créditos por ciclo "
                f"(actual: {creditos_actuales}, curso: +{curso.creditos})."
            )

        nueva = Matricula(
            id_matricula=self._generar_id_matricula(),
            codigo_estudiante=est.codigo,
            codigo_curso=curso.codigo,
            periodo=periodo_norm,
            evaluacion=Evaluacion(),
            estado_matricula="Matriculado",
            fecha_matricula=date.today().isoformat(),
        )
        self._matriculas[nueva.id_matricula] = nueva
        self.repositorio.guardar_matriculas(self.matriculas)
        return nueva

    def registrar_notas(
        self,
        id_matricula: str,
        ec: float | None = None,
        ep: float | None = None,
        ef: float | None = None,
        sustitutorio: float | None = None,
    ) -> Matricula:
        mid = id_matricula.strip().upper()
        actual = self._matriculas.get(mid)
        if not actual:
            raise ValueError(f"Matrícula '{id_matricula}' no encontrada.")
        if actual.estado_matricula == "Retirado":
            raise ValueError("No se pueden registrar notas en una matrícula retirada.")

        evaluacion_base = actual.evaluacion.con_notas(ec=ec, ep=ep, ef=ef)

        if sustitutorio is not None:
            nota_sin_sust = calcular_promedio_vigesimal(
                Evaluacion(ec=evaluacion_base.ec, ep=evaluacion_base.ep, ef=evaluacion_base.ef)
            )
            if not puede_rendir_sustitutorio(evaluacion_base, nota_sin_sust):
                raise ValueError(
                    "No cumple requisitos para sustitutorio (requiere EC, EP y EF completas y promedio >= 7.0)."
                )
            evaluacion_final = evaluacion_base.con_notas(sustitutorio=sustitutorio)
        else:
            evaluacion_final = evaluacion_base

        # Transformación inmutable (paradigma funcional sobre dataclass frozen)
        actualizada = actual.con_evaluacion(evaluacion_final)
        self._matriculas[mid] = actualizada
        self.repositorio.guardar_matriculas(self.matriculas)
        return actualizada

    def retirar_curso(self, id_matricula: str) -> Matricula:
        mid = id_matricula.strip().upper()
        actual = self._matriculas.get(mid)
        if not actual:
            raise ValueError(f"Matrícula '{id_matricula}' no encontrada.")
        if actual.estado_matricula == "Retirado":
            raise ValueError(f"La matrícula '{mid}' ya se encuentra retirada.")

        retirada = actual.como_retirada()
        self._matriculas[mid] = retirada
        self.repositorio.guardar_matriculas(self.matriculas)
        return retirada

    # --- Consultas académicas y reportes funcionales ---
    def obtener_boleta_estudiante(
        self, codigo_estudiante: str, periodo: str = PERIODO_ACTUAL
    ) -> dict[str, Any]:
        est = self.obtener_estudiante(codigo_estudiante)
        if not est:
            raise ValueError(f"Estudiante '{codigo_estudiante}' no encontrado.")

        mats = self.obtener_matriculas_estudiante(est.codigo, periodo)
        detalle_cursos = []
        for mat in mats:
            curso = self._cursos.get(mat.codigo_curso)
            prom = calcular_promedio_vigesimal(mat.evaluacion)
            nota_red = redondear_nota_peru(prom) if prom is not None else None
            condicion = determinar_condicion(prom, mat.estado_matricula)
            detalle_cursos.append(
                {
                    "id_matricula": mat.id_matricula,
                    "codigo_curso": mat.codigo_curso,
                    "nombre_curso": curso.nombre if curso else mat.codigo_curso,
                    "creditos": curso.creditos if curso else 0,
                    "ec": mat.evaluacion.ec,
                    "ep": mat.evaluacion.ep,
                    "ef": mat.evaluacion.ef,
                    "sustitutorio": mat.evaluacion.sustitutorio,
                    "promedio_decimal": prom,
                    "nota_final": nota_red,
                    "condicion": condicion,
                    "estado_matricula": mat.estado_matricula,
                }
            )

        creditos = calcular_creditos_inscritos(mats, self._cursos)
        promedio_ponderado = calcular_promedio_ponderado_creditos(mats, self._cursos)

        return {
            "estudiante": est,
            "periodo": periodo,
            "cursos": detalle_cursos,
            "total_creditos": creditos,
            "promedio_ponderado": promedio_ponderado,
            "rendimiento": (
                clasificar_rendimiento(promedio_ponderado)
                if promedio_ponderado is not None
                else "Pendiente"
            ),
            "pension_escalas": {
                "Escala A (0% desc.)": calcular_pension_escala_a(creditos),
                "Escala B (15% desc.)": calcular_pension_escala_b(creditos),
                "Escala C (30% desc.)": calcular_pension_escala_c(creditos),
            },
        }

    def obtener_ranking_funcional(self) -> list[dict[str, Any]]:
        """Delega el cálculo completo del cuadro de mérito al pipeline funcional."""
        return construir_ranking_funcional(
            self._estudiantes.values(),
            self._matriculas.values(),
            self._cursos,
        )

    def evaluar_reglas_estudiante(
        self, codigo_estudiante: str, periodo: str = PERIODO_ACTUAL
    ) -> dict[str, Any]:
        """Ejecuta el motor de inferencia lógico sobre las reglas reglamentarias UTP."""
        from sistema_universitario.logica.reglas_academicas import (
            evaluar_situacion_logica_estudiante,
        )

        if not self.obtener_estudiante(codigo_estudiante):
            raise ValueError(f"Estudiante '{codigo_estudiante}' no encontrado.")
        return evaluar_situacion_logica_estudiante(self, codigo_estudiante, periodo=periodo)

    def obtener_cadena_prerequisitos(self, codigo_curso: str) -> list[Curso]:
        """Deduce mediante clausura transitiva (paradigma lógico) todos los prerequisitos de un curso."""
        from sistema_universitario.logica.reglas_academicas import construir_base_academica

        cod = codigo_curso.strip().upper()
        if cod not in self._cursos:
            raise ValueError(f"Curso '{codigo_curso}' no encontrado en el catálogo.")

        bc = construir_base_academica(self)
        codigos_prereq = [p for _, p in bc.consultar("requiere", cod, None)]
        cursos_prereq = [self._cursos[p] for p in codigos_prereq if p in self._cursos]
        return ordenar_por(lambda c: (c.ciclo, c.codigo))(cursos_prereq)
