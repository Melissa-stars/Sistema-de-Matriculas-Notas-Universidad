"""Pruebas unitarias e integración del Sistema de Matrículas y Notas - UTP."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from pathlib import Path
import tempfile
import unittest

import pandas as pd

from sistema_universitario.analisis.estadisticas import AnalizadorAcademico
from sistema_universitario.analisis.limpieza import limpiar_datos_matriculas
from sistema_universitario.funcional.calculos import (
    calcular_nota_necesaria_ef,
    calcular_pension_escala_a,
    calcular_pension_escala_b,
    calcular_promedio_vigesimal,
    componer,
    crear_calculador_ponderado,
)
from sistema_universitario.funcional.reglas_peru import (
    clasificar_orden_merito,
    determinar_condicion,
    redondear_nota_peru,
)
from sistema_universitario.modelos.curso import Curso
from sistema_universitario.modelos.estudiante import Estudiante
from sistema_universitario.modelos.matricula import Evaluacion
from sistema_universitario.servicios.gestion_academica import SistemaAcademico
from sistema_universitario.servicios.repositorio import RepositorioCSV


class TestSistemaUniversitarioUTP(unittest.TestCase):
    def test_validacion_dni_y_herencia_poo_utp(self) -> None:
        est = Estudiante(
            codigo="U26201001",
            dni="72458190",
            nombres="ana maría",
            apellidos="quispe flores",
            carrera="Ingeniería de Sistemas e Informática",
            ciclo=4,
            sede="Lima Centro",
        )
        self.assertEqual(est.nombre_completo, "Quispe Flores, Ana María")
        self.assertEqual(est.facultad, "Facultad de Ingeniería")
        self.assertEqual(est.correo, "u26201001@utp.edu.pe")
        self.assertEqual(est.ciclo_romano, "IV")

        with self.assertRaises(ValueError):
            Estudiante(
                codigo="U26201002",
                dni="1234",  # DNI peruano inválido
                nombres="Luis",
                apellidos="Rojas",
                carrera="Derecho",
                ciclo=1,
            )

    def test_inmutabilidad_dataclasses(self) -> None:
        curso = Curso("IS900", "Compiladores", 4, 7, "Facultad de Ingeniería", "Dr. Ruiz")
        with self.assertRaises(FrozenInstanceError):
            curso.creditos = 5  # type: ignore[misc]

    def test_reglas_funcionales_utp_y_sustitutorio(self) -> None:
        # Reglamento UTP: nota mínima aprobatoria 12 (0.5 redondea a favor -> 11.5 = 12 Aprobado)
        self.assertEqual(redondear_nota_peru(11.5), 12)
        self.assertEqual(redondear_nota_peru(11.49), 11)
        self.assertEqual(determinar_condicion(11.5), "Aprobado")
        self.assertEqual(determinar_condicion(11.4), "Desaprobado")
        self.assertEqual(determinar_condicion(10.5), "Desaprobado")

        # Sustitutorio reemplaza la nota más baja entre EP y EF
        ev_sin_sust = Evaluacion(ec=12.0, ep=6.0, ef=11.0)
        ev_con_sust = ev_sin_sust.con_notas(sustitutorio=14.0)
        self.assertAlmostEqual(calcular_promedio_vigesimal(ev_sin_sust) or 0.0, 9.9, places=2)
        self.assertAlmostEqual(calcular_promedio_vigesimal(ev_con_sust) or 0.0, 12.3, places=2)

        # Closure personalizado + composición + partial
        calc_alt = crear_calculador_ponderado({"ec": 0.5, "ep": 0.25, "ef": 0.25})
        self.assertAlmostEqual(calc_alt(Evaluacion(16, 12, 12)) or 0.0, 14.0, places=2)
        fn_compuesta = componer(lambda x: x + 1, lambda x: x * 2)
        self.assertEqual(fn_compuesta(5), 11)
        self.assertGreater(calcular_pension_escala_a(18), calcular_pension_escala_b(18))
        self.assertEqual(clasificar_orden_merito(1, 36), "Décimo Superior")
        # Simulador EF UTP: EC=12 (4.8) + EP=10 (3.0) = 7.8 -> para 11.5 falta 3.7 / 0.3 = 12.33
        self.assertAlmostEqual(calcular_nota_necesaria_ef(12.0, 10.0, nota_objetivo=12), 12.33, places=2)

    def test_limpieza_pandas_numpy_y_auditoria(self) -> None:
        df_sucio = pd.DataFrame(
            [
                {"id_matricula": " mat-1 ", "codigo_estudiante": " u24201001 ", "codigo_curso": "is101", "periodo": "2026-2", "ec": 24.0, "ep": -2.0, "ef": 14.0, "sustitutorio": None, "estado_matricula": "MATRICULADO", "fecha_matricula": "2026-08-10"},
                {"id_matricula": " mat-1 ", "codigo_estudiante": " u24201001 ", "codigo_curso": "is101", "periodo": "2026-2", "ec": 24.0, "ep": -2.0, "ef": 14.0, "sustitutorio": None, "estado_matricula": "MATRICULADO", "fecha_matricula": "2026-08-10"},
                {"id_matricula": "MAT-2", "codigo_estudiante": "U24201002", "codigo_curso": "IS101", "periodo": "2026-2", "ec": 14.0, "ep": "NSP", "ef": 15.0, "sustitutorio": None, "estado_matricula": "Matriculado", "fecha_matricula": "2026-08-11"},
            ]
        )
        res = limpiar_datos_matriculas(df_sucio, estrategia_nulos="mediana_curso")
        self.assertEqual(res.auditoria["duplicados_exactos_eliminados"], 1)
        self.assertEqual(res.auditoria["outliers_vigesimales_corregidos"], 2)
        self.assertEqual(res.auditoria["nulos_evaluacion_tratados"], 1)
        self.assertEqual(len(res.dataframe), 2)
        self.assertEqual(float(res.dataframe.loc[0, "ec"]), 20.0)
        self.assertEqual(float(res.dataframe.loc[0, "ep"]), 0.0)

    def test_integracion_sistema_utp_y_coincidencia_multiparadigma(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = RepositorioCSV(
                ruta_estudiantes=base / "estudiantes.csv",
                ruta_cursos=base / "cursos.csv",
                ruta_matriculas=base / "matriculas.csv",
                ruta_matriculas_raw=base / "matriculas_raw.csv",
            )
            sistema = SistemaAcademico(repositorio=repo)

            # Garantizar al menos 30 estudiantes precargados
            self.assertGreaterEqual(len(sistema.estudiantes), 30)
            self.assertGreaterEqual(len(sistema.matriculas), 150)

            est_nuevo = sistema.registrar_estudiante(
                dni="79999999",
                nombres="Carlos",
                apellidos="Mendoza",
                carrera="Ingeniería de Sistemas e Informática",
                ciclo=2,
                sede="Arequipa",
            )
            self.assertTrue(est_nuevo.codigo.startswith("U"))
            self.assertTrue(est_nuevo.correo.endswith("@utp.edu.pe"))

            # Verificar corrección de datos personales del estudiante
            est_editado = sistema.actualizar_estudiante(
                est_nuevo.codigo,
                nombres="Carlos Alberto",
                apellidos="Mendoza Ramos",
                ciclo=3,
                sede="Lima Centro",
            )
            self.assertEqual(est_editado.nombre_completo, "Mendoza Ramos, Carlos Alberto")
            self.assertEqual(est_editado.ciclo, 3)
            self.assertEqual(est_editado.sede, "Lima Centro")

            m1 = sistema.matricular_estudiante(est_nuevo.codigo, "IS101")
            sistema.registrar_notas(m1.id_matricula, ec=15, ep=14, ef=16)
            boleta = sistema.obtener_boleta_estudiante(est_nuevo.codigo)
            self.assertEqual(boleta["total_creditos"], 4)
            self.assertEqual(boleta["promedio_ponderado"], 15.0)

            # Verificar coincidencia exacta entre ranking funcional puro y Pandas/NumPy
            ranking_func = sistema.obtener_ranking_funcional()
            analizador = AnalizadorAcademico.desde_archivos(
                ruta_estudiantes=repo.ruta_estudiantes,
                ruta_cursos=repo.ruta_cursos,
                ruta_matriculas=repo.ruta_matriculas,
            )
            df_merito = analizador.orden_merito_estudiantes()
            self.assertEqual(len(ranking_func), len(df_merito))
            for f_row, p_row in zip(ranking_func, df_merito.itertuples(index=False)):
                self.assertEqual(f_row["codigo"], str(p_row.codigo_estudiante))
                self.assertAlmostEqual(
                    f_row["promedio_ponderado"], float(p_row.promedio_ponderado), places=2
                )

            analizador_raw = AnalizadorAcademico.desde_archivos(
                ruta_estudiantes=repo.ruta_estudiantes,
                ruta_cursos=repo.ruta_cursos,
                ruta_matriculas=repo.ruta_matriculas_raw,
            )
            self.assertGreater(analizador_raw.auditoria["duplicados_exactos_eliminados"], 0)
            self.assertGreater(analizador_raw.auditoria["outliers_vigesimales_corregidos"], 0)
            self.assertGreater(analizador_raw.auditoria["nulos_evaluacion_tratados"], 0)

            comp = analizador.resumen_comparativo_estudiante("U24201001")
            self.assertTrue(comp["tiene_notas"])
            self.assertIsNotNone(comp["puesto_carrera"])

    def test_motor_inferencia_paradigma_logico_utp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = RepositorioCSV(
                ruta_estudiantes=base / "estudiantes.csv",
                ruta_cursos=base / "cursos.csv",
                ruta_matriculas=base / "matriculas.csv",
                ruta_matriculas_raw=base / "matriculas_raw.csv",
            )
            sistema = SistemaAcademico(repositorio=repo)

            # 1. Verificar clausura transitiva de prerequisitos (IS401 -> IS301 -> IS201 -> IS101)
            cadena = sistema.obtener_cadena_prerequisitos("IS401")
            codigos = [c.codigo for c in cadena]
            self.assertEqual(codigos, ["IS101", "IS201", "IS301"])

            # 2. Estudiante destacado (U24201001): debe inferir Alumno Regular, Cuadro de Honor y Beca
            eval_top = sistema.evaluar_reglas_estudiante("U24201001")
            predicados_top = {d["predicado"] for d in eval_top["dictamenes"]}
            self.assertIn("alumno_regular", predicados_top)
            self.assertIn("cuadro_honor_utp", predicados_top)
            self.assertIn("elegible_beca_excelencia", predicados_top)
            self.assertNotIn("requiere_tutoria_sae", predicados_top)

            # 3. Estudiante con bajo rendimiento (U25201028): debe inferir Alerta SAE
            eval_riesgo = sistema.evaluar_reglas_estudiante("U25201028")
            predicados_riesgo = {d["predicado"] for d in eval_riesgo["dictamenes"]}
            self.assertIn("requiere_tutoria_sae", predicados_riesgo)
            self.assertNotIn("elegible_beca_excelencia", predicados_riesgo)


if __name__ == "__main__":
    unittest.main()
