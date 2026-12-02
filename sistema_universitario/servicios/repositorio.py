"""Persistencia CSV y generador de dataset realista para la Universidad Tecnológica del Perú (UTP)."""

from __future__ import annotations

import csv
from pathlib import Path
import random
from typing import Iterable

from sistema_universitario.config import (
    ARCHIVO_CURSOS,
    ARCHIVO_ESTUDIANTES,
    ARCHIVO_MATRICULAS,
    ARCHIVO_MATRICULAS_RAW,
    DATA_DIR,
    PERIODO_ACTUAL,
    REPORTES_DIR,
    UMBRAL_REDONDEO_APROBACION,
)
from sistema_universitario.modelos.curso import Curso
from sistema_universitario.modelos.estudiante import Estudiante
from sistema_universitario.modelos.matricula import Evaluacion, Matricula


# 36 estudiantes UTP con códigos oficiales (U24.../U25...) distribuidos en los campus UTP del Perú
_DATOS_ESTUDIANTES_UTP: list[tuple[str, str, str, str, str, int, str]] = [
    ("U24201001", "72458190", "Valeria Sofía", "Quispe Mamani", "Ingeniería de Sistemas e Informática", 5, "Lima Centro"),
    ("U24201002", "71893422", "Mateo Alejandro", "Flores Chávez", "Ingeniería de Sistemas e Informática", 5, "Lima Norte"),
    ("U24201003", "73910456", "Camila Lucía", "Mendoza Rojas", "Ingeniería de Sistemas e Informática", 4, "Arequipa"),
    ("U24201004", "70451983", "Sebastián Diego", "Huamán Paredes", "Ingeniería de Sistemas e Informática", 6, "Huancayo"),
    ("U24201005", "74582011", "Luciana Beatriz", "Espinoza Salazar", "Ingeniería de Sistemas e Informática", 3, "Trujillo"),
    ("U24201006", "72109487", "Thiago Gabriel", "Castillo Vargas", "Ingeniería de Sistemas e Informática", 5, "Piura"),
    ("U24201007", "75623194", "Mariana Fernanda", "Gutiérrez Torres", "Ingeniería Industrial", 6, "Lima Sur"),
    ("U24201008", "71284930", "Joaquín Andrés", "Ramos Medina", "Ingeniería Industrial", 4, "Arequipa"),
    ("U24201009", "73490128", "Antonella Ximena", "Díaz Morales", "Ingeniería Industrial", 5, "Trujillo"),
    ("U24201010", "70983412", "Rodrigo Alonso", "Herrera Campos", "Ingeniería Industrial", 3, "Lima Este - SJL"),
    ("U24201011", "74129850", "Gabriela Paola", "Cárdenas Silva", "Ingeniería Industrial", 7, "Chiclayo"),
    ("U24201012", "72845109", "Bruno Eduardo", "Delgado Ortiz", "Ingeniería Industrial", 5, "Piura"),
    ("U24201013", "76012938", "Sofía Alejandra", "Vásquez León", "Administración de Empresas", 4, "Lima Centro"),
    ("U24201014", "71564829", "Nicolás Renzo", "Romero Aguilar", "Administración de Empresas", 6, "Arequipa"),
    ("U24201015", "73829104", "Ariana Milagros", "Navarro Peña", "Administración de Empresas", 3, "Lima Norte"),
    ("U24201016", "70291847", "Fabrizio Martín", "Sánchez Cruz", "Administración de Empresas", 5, "Trujillo"),
    ("U24201017", "74910283", "Daniela Celeste", "Poma Vilca", "Administración de Empresas", 4, "Huancayo"),
    ("U24201018", "72348910", "Leonardo Jesús", "Lozano Ríos", "Administración de Empresas", 6, "Chiclayo"),
    ("U24201019", "75102948", "Fiorella Estefanía", "Alvarado Núñez", "Contabilidad", 5, "Lima Centro"),
    ("U24201020", "71928374", "Cristian Omar", "Córdova Reyes", "Contabilidad", 4, "Arequipa"),
    ("U24201021", "73049581", "Andrea Katherine", "Vega Montoya", "Contabilidad", 6, "Trujillo"),
    ("U24201022", "70837462", "Mauricio Piero", "Palomino Soto", "Contabilidad", 3, "Lima Sur"),
    ("U24201023", "74628193", "Claudia Patricia", "Ticona Apaza", "Contabilidad", 5, "Ica"),
    ("U24201024", "72519084", "Gianfranco Luis", "Bautista Pérez", "Contabilidad", 7, "Piura"),
    ("U25201025", "75839201", "Jimena Alessandra", "Chávez Benites", "Derecho", 4, "Lima Centro"),
    ("U25201026", "71402938", "Alejandro César", "Morales Guevara", "Derecho", 6, "Arequipa"),
    ("U25201027", "73619284", "Kiara Nicole", "Zavala Contreras", "Derecho", 5, "Lima Norte"),
    ("U25201028", "70192837", "Esteban Daniel", "Cabrera Luna", "Derecho", 3, "Chimbote"),
    ("U25201029", "74391028", "Brenda Carolina", "Condori Quispe", "Derecho", 5, "Huancayo"),
    ("U25201030", "72910483", "Adrián Fernando", "Meza Carranza", "Derecho", 4, "Chiclayo"),
    ("U25201031", "75492018", "Micaela Romina", "Villanueva Prado", "Psicología", 5, "Lima Sur"),
    ("U25201032", "71728394", "Emilio Arturo", "Ortega Palacios", "Psicología", 4, "Arequipa"),
    ("U25201033", "73284910", "Natalia Isabel", "Gamarra Flores", "Psicología", 6, "Lima Este - SJL"),
    ("U25201034", "70649281", "Kevin Alexis", "Yupanqui Huanca", "Psicología", 3, "Ica"),
    ("U25201035", "74820193", "Alessia Renata", "Serrano Bazán", "Psicología", 5, "Trujillo"),
    ("U25201036", "72048195", "Diego Marcelo", "Paredes Quiroz", "Psicología", 4, "Chimbote"),
]

_DATOS_CURSOS_UTP: list[tuple[str, str, int, int, str, str, str]] = [
    ("IS101", "Taller de Programación", 4, 1, "Facultad de Ingeniería", "Mg. Carlos Peña", ""),
    ("IS201", "Algoritmos y Estructuras de Datos", 4, 2, "Facultad de Ingeniería", "Dr. Jorge Luján", "IS101"),
    ("IS301", "Base de Datos", 4, 3, "Facultad de Ingeniería", "Mg. Rosa Valdivia", "IS201"),
    ("IS401", "Curso Integrador I: Sistemas - Software", 4, 4, "Facultad de Ingeniería", "Dr. Miguel Cáceres", "IS301"),
    ("IS501", "Programación Multiparadigma y Ciencia de Datos", 3, 5, "Facultad de Ingeniería", "Mg. Elena Morales", "IS301"),
    ("II101", "Cálculo Aplicado a la Ingeniería", 5, 1, "Facultad de Ingeniería", "Dr. Luis Arévalo", ""),
    ("II201", "Estadística Descriptiva y Probabilidades", 4, 2, "Facultad de Ingeniería", "Mg. Patricia Solís", "II101"),
    ("II301", "Investigación Operativa", 4, 3, "Facultad de Ingeniería", "Mg. Héctor Zambrano", "II201"),
    ("II401", "Gestión de la Calidad", 3, 4, "Facultad de Ingeniería", "Mg. Silvia Mendoza", "II301"),
    ("AE101", "Introducción a la Administración", 3, 1, "Facultad de Administración y Negocios", "Mg. Alberto Rivas", ""),
    ("AE201", "Economía General y Mercados", 4, 2, "Facultad de Administración y Negocios", "Dr. Julio Ugarte", "AE101"),
    ("AE301", "Finanzas Corporativas", 4, 3, "Facultad de Administración y Negocios", "Mg. Carmen Bellido", "AE201"),
    ("CF101", "Contabilidad General", 4, 1, "Facultad de Administración y Negocios", "CPC. Marco Dávila", ""),
    ("CF201", "Legislación Tributaria (SUNAT)", 4, 2, "Facultad de Administración y Negocios", "CPC. Diana Robles", "CF101"),
    ("CF301", "Auditoría Financiera", 3, 3, "Facultad de Administración y Negocios", "Mg. Óscar Alarcón", "CF201"),
    ("DE101", "Derecho Constitucional Peruano", 4, 1, "Facultad de Derecho y Ciencias Humanas", "Dr. Ernesto Landa", ""),
    ("DE201", "Derecho Civil: Acto Jurídico y Obligaciones", 4, 2, "Facultad de Derecho y Ciencias Humanas", "Dra. Lucía Paredes", "DE101"),
    ("DE301", "Derecho Procesal Penal", 3, 3, "Facultad de Derecho y Ciencias Humanas", "Dr. César San Martín", "DE201"),
    ("PS101", "Introducción a la Psicología", 4, 1, "Facultad de Derecho y Ciencias Humanas", "Mg. Verónica Tapia", ""),
    ("PS201", "Pruebas Psicológicas y Psicometría", 4, 2, "Facultad de Derecho y Ciencias Humanas", "Dra. Mónica Salas", "PS101"),
    ("PS301", "Psicología Organizacional", 3, 3, "Facultad de Derecho y Ciencias Humanas", "Mg. Raúl Cordero", "PS101"),
    ("EG101", "Comprensión y Redacción de Textos I", 3, 1, "Facultad de Derecho y Ciencias Humanas", "Mg. Teresa Quispe", ""),
    ("EG102", "Ciudadanía y Reflexión Ética", 2, 2, "Facultad de Derecho y Ciencias Humanas", "Mg. Fernando Prado", ""),
]

_CURSOS_POR_CARRERA: dict[str, list[str]] = {
    "Ingeniería de Sistemas e Informática": ["IS101", "IS201", "IS301", "IS401", "IS501", "II201", "EG101"],
    "Ingeniería Industrial": ["II101", "II201", "II301", "II401", "IS101", "AE101", "EG102"],
    "Administración de Empresas": ["AE101", "AE201", "AE301", "CF101", "II201", "EG101", "EG102"],
    "Contabilidad": ["CF101", "CF201", "CF301", "AE201", "AE301", "EG101", "EG102"],
    "Derecho": ["DE101", "DE201", "DE301", "AE101", "EG101", "EG102"],
    "Psicología": ["PS101", "PS201", "PS301", "II201", "EG101", "EG102"],
}


class RepositorioCSV:
    """Gestiona la persistencia de estudiantes, cursos y matrículas UTP en archivos CSV."""

    def __init__(
        self,
        ruta_estudiantes: Path = ARCHIVO_ESTUDIANTES,
        ruta_cursos: Path = ARCHIVO_CURSOS,
        ruta_matriculas: Path = ARCHIVO_MATRICULAS,
        ruta_matriculas_raw: Path = ARCHIVO_MATRICULAS_RAW,
    ) -> None:
        self.ruta_estudiantes = Path(ruta_estudiantes)
        self.ruta_cursos = Path(ruta_cursos)
        self.ruta_matriculas = Path(ruta_matriculas)
        self.ruta_matriculas_raw = Path(ruta_matriculas_raw)

        self.ruta_estudiantes.parent.mkdir(parents=True, exist_ok=True)
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        REPORTES_DIR.mkdir(parents=True, exist_ok=True)

    def inicializar_si_vacio(self) -> bool:
        """Crea el dataset inicial UTP (36 estudiantes, 23 cursos, 180 matrículas) si no existe."""
        if (
            self.ruta_estudiantes.exists()
            and self.ruta_cursos.exists()
            and self.ruta_matriculas.exists()
        ):
            if not self.ruta_matriculas_raw.exists():
                matriculas = self.cargar_matriculas()
                self._generar_raw_demo(matriculas)
            return False

        estudiantes, cursos, matriculas = self.generar_dataset_peru_inicial()
        self.guardar_estudiantes(estudiantes)
        self.guardar_cursos(cursos)
        self.guardar_matriculas(matriculas)
        self._generar_raw_demo(matriculas)
        return True

    def generar_dataset_peru_inicial(
        self, semilla: int = 2026
    ) -> tuple[list[Estudiante], list[Curso], list[Matricula]]:
        """Genera un conjunto realista y determinístico adaptado a la UTP."""
        rng = random.Random(semilla)

        estudiantes = [
            Estudiante(
                codigo=codigo,
                dni=dni,
                nombres=nombres,
                apellidos=apellidos,
                carrera=carrera,
                ciclo=ciclo,
                sede=sede,
            )
            for codigo, dni, nombres, apellidos, carrera, ciclo, sede in _DATOS_ESTUDIANTES_UTP
        ]

        cursos = [
            Curso(
                codigo=codigo,
                nombre=nombre,
                creditos=creditos,
                ciclo=ciclo,
                facultad=facultad,
                docente=docente,
                prerequisito=prereq,
            )
            for codigo, nombre, creditos, ciclo, facultad, docente, prereq in _DATOS_CURSOS_UTP
        ]

        # Perfiles de rendimiento realistas (excelente, bueno, regular UTP >= 12, en riesgo < 12)
        perfiles_base = [
            18.4, 15.8, 16.9, 13.8, 12.1, 10.2,
            17.8, 14.4, 16.1, 10.6, 18.0, 12.9,
            15.5, 13.9, 17.2, 10.4, 14.9, 12.6,
            18.6, 14.2, 15.9, 10.9, 16.4, 12.3,
            17.5, 13.5, 15.0, 9.6, 16.8, 13.1,
            18.1, 14.6, 16.2, 10.8, 15.3, 13.6,
        ]

        matriculas: list[Matricula] = []
        contador = 1

        for idx, est in enumerate(estudiantes):
            pool = _CURSOS_POR_CARRERA[est.carrera]
            cursos_elegidos = pool[:5]
            base = perfiles_base[idx % len(perfiles_base)]

            for j, cod_curso in enumerate(cursos_elegidos):
                ajuste_dificultad = -1.6 if cod_curso in {"II101", "IS201", "CF201", "II301"} else 0.3
                media_local = max(4.0, min(19.5, base + ajuste_dificultad))

                if idx in {9, 27} and j == 4:
                    matriculas.append(
                        Matricula(
                            id_matricula=f"MAT-{contador:04d}",
                            codigo_estudiante=est.codigo,
                            codigo_curso=cod_curso,
                            periodo=PERIODO_ACTUAL,
                            evaluacion=Evaluacion(ec=round(rng.uniform(7.0, 10.5), 1)),
                            estado_matricula="Retirado",
                            fecha_matricula="2026-08-18",
                        )
                    )
                    contador += 1
                    continue

                ec = round(max(0.0, min(20.0, rng.gauss(media_local + 0.6, 1.5))), 1)
                ep = round(max(0.0, min(20.0, rng.gauss(media_local - 0.3, 1.9))), 1)
                ef = round(max(0.0, min(20.0, rng.gauss(media_local - 0.1, 1.8))), 1)

                # Examen sustitutorio para casos desaprobados rescatables bajo reglamento UTP (< 11.5)
                prom_temp = 0.4 * ec + 0.3 * ep + 0.3 * ef
                sust: float | None = None
                if 7.5 <= prom_temp < UMBRAL_REDONDEO_APROBACION and rng.random() < 0.45:
                    sust = round(max(11.0, min(16.5, rng.gauss(13.8, 1.4))), 1)

                matriculas.append(
                    Matricula(
                        id_matricula=f"MAT-{contador:04d}",
                        codigo_estudiante=est.codigo,
                        codigo_curso=cod_curso,
                        periodo=PERIODO_ACTUAL,
                        evaluacion=Evaluacion(ec=ec, ep=ep, ef=ef, sustitutorio=sust),
                        estado_matricula="Matriculado",
                        fecha_matricula=f"2026-08-{10 + (idx % 12):02d}",
                    )
                )
                contador += 1

        return estudiantes, cursos, matriculas

    def _generar_raw_demo(self, matriculas_limpias: list[Matricula]) -> None:
        """Genera un archivo CSV crudo con anomalías realistas para demostrar limpieza en pandas/numpy."""
        filas = [m.to_dict() for m in matriculas_limpias]
        if len(filas) < 25:
            return

        rng = random.Random(99)
        filas_sucias = [dict(f) for f in filas]

        anomalias_notas = [
            (2, "ep", 23.5),
            (7, "ef", -2.0),
            (15, "ec", 25.0),
            (22, "ep", -1.5),
            (30, "ef", 21.8),
        ]
        for idx, campo, valor in anomalias_notas:
            if idx < len(filas_sucias):
                filas_sucias[idx][campo] = valor

        for idx, campo in [(4, "ep"), (11, "ef"), (19, "ec"), (26, "ef"), (35, "ep"), (42, "ec")]:
            if idx < len(filas_sucias):
                filas_sucias[idx][campo] = "NSP" if idx % 2 == 0 else ""

        for idx in [1, 5, 10, 14, 18, 25]:
            if idx < len(filas_sucias):
                filas_sucias[idx]["codigo_estudiante"] = f"  {str(filas_sucias[idx]['codigo_estudiante']).lower()} "
                filas_sucias[idx]["codigo_curso"] = f" {str(filas_sucias[idx]['codigo_curso']).lower()}  "
                filas_sucias[idx]["estado_matricula"] = str(filas_sucias[idx]["estado_matricula"]).upper()

        duplicados = [dict(filas_sucias[i]) for i in [0, 3, 8, 12, 20]]
        for dup in duplicados:
            filas_sucias.append(dup)

        dup_clave = dict(filas_sucias[6])
        dup_clave["id_matricula"] = "MAT-9999"
        filas_sucias.append(dup_clave)

        rng.shuffle(filas_sucias)
        self._escribir_csv(
            self.ruta_matriculas_raw,
            filas_sucias,
            fieldnames=list(filas_sucias[0].keys()),
        )

    @staticmethod
    def _escribir_csv(ruta: Path, filas: list[dict], fieldnames: list[str]) -> None:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        with ruta.open("w", encoding="utf-8-sig", newline="") as archivo:
            writer = csv.DictWriter(archivo, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(filas)

    @staticmethod
    def _leer_csv(ruta: Path) -> list[dict[str, str]]:
        if not ruta.exists():
            return []
        with ruta.open("r", encoding="utf-8-sig", newline="") as archivo:
            return list(csv.DictReader(archivo))

    def cargar_estudiantes(self) -> list[Estudiante]:
        return [Estudiante.from_dict(fila) for fila in self._leer_csv(self.ruta_estudiantes)]

    def guardar_estudiantes(self, estudiantes: Iterable[Estudiante]) -> None:
        filas = [e.to_dict() for e in estudiantes]
        campos = [
            "codigo_estudiante",
            "dni",
            "nombres",
            "apellidos",
            "carrera",
            "facultad",
            "ciclo",
            "sede",
            "correo",
            "estado",
        ]
        self._escribir_csv(self.ruta_estudiantes, filas, campos)

    def cargar_cursos(self) -> list[Curso]:
        return [Curso.from_dict(fila) for fila in self._leer_csv(self.ruta_cursos)]

    def guardar_cursos(self, cursos: Iterable[Curso]) -> None:
        filas = [c.to_dict() for c in cursos]
        campos = [
            "codigo_curso",
            "nombre_curso",
            "creditos",
            "ciclo",
            "facultad",
            "docente",
            "prerequisito",
        ]
        self._escribir_csv(self.ruta_cursos, filas, campos)

    def cargar_matriculas(self) -> list[Matricula]:
        return [Matricula.from_dict(fila) for fila in self._leer_csv(self.ruta_matriculas)]

    def guardar_matriculas(self, matriculas: Iterable[Matricula]) -> None:
        filas = [m.to_dict() for m in matriculas]
        campos = [
            "id_matricula",
            "codigo_estudiante",
            "codigo_curso",
            "periodo",
            "ec",
            "ep",
            "ef",
            "sustitutorio",
            "estado_matricula",
            "fecha_matricula",
        ]
        self._escribir_csv(self.ruta_matriculas, filas, campos)
