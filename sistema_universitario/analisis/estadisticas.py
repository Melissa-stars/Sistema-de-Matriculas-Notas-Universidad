"""Análisis estadístico universitario con pandas y numpy adaptado al Perú."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from sistema_universitario.analisis.limpieza import construir_dataset_integrado
from sistema_universitario.config import (
    ARCHIVO_CURSOS,
    ARCHIVO_ESTUDIANTES,
    ARCHIVO_MATRICULAS,
    NOTA_MINIMA_APROBATORIA,
    REPORTES_DIR,
)
from sistema_universitario.funcional.reglas_peru import clasificar_orden_merito


class AnalizadorAcademico:
    """Realiza análisis descriptivo, orden de mérito, correlaciones y alertas de riesgo."""

    def __init__(self, df_integrado: pd.DataFrame, auditoria: dict[str, Any]) -> None:
        self.df = df_integrado.copy()
        self.auditoria = auditoria
        self.df_evaluados = self.df[
            (self.df["estado_matricula"] == "Matriculado") & self.df["nota_decimal"].notna()
        ].copy()

    @classmethod
    def desde_archivos(
        cls,
        ruta_estudiantes: Path = ARCHIVO_ESTUDIANTES,
        ruta_cursos: Path = ARCHIVO_CURSOS,
        ruta_matriculas: Path = ARCHIVO_MATRICULAS,
        estrategia_nulos: str = "mediana_curso",
    ) -> AnalizadorAcademico:
        df_integrado, auditoria = construir_dataset_integrado(
            ruta_estudiantes=ruta_estudiantes,
            ruta_cursos=ruta_cursos,
            ruta_matriculas=ruta_matriculas,
            estrategia_nulos=estrategia_nulos,
        )
        return cls(df_integrado=df_integrado, auditoria=auditoria)

    def resumen_global(self) -> dict[str, Any]:
        """Calcula indicadores estadísticos globales usando numpy."""
        notas = self.df_evaluados["nota_decimal"].to_numpy(dtype=float)
        if len(notas) == 0:
            return {
                "total_estudiantes": 0,
                "total_cursos": 0,
                "total_matriculas": 0,
                "evaluaciones_completas": 0,
                "media": 0.0,
                "mediana": 0.0,
                "desv_estandar": 0.0,
                "varianza": 0.0,
                "minimo": 0.0,
                "maximo": 0.0,
                "p25": 0.0,
                "p75": 0.0,
                "p90": 0.0,
                "iqr": 0.0,
                "tasa_aprobacion": 0.0,
                "total_aprobados": 0,
                "total_desaprobados": 0,
                "total_retirados": int((self.df["estado_matricula"] == "Retirado").sum()),
            }

        p25, p50, p75, p90 = np.percentile(notas, [25, 50, 75, 90])
        aprobados = int((self.df_evaluados["condicion"] == "Aprobado").sum())
        desaprobados = int((self.df_evaluados["condicion"] == "Desaprobado").sum())

        return {
            "total_estudiantes": int(self.df["codigo_estudiante"].nunique()),
            "total_cursos": int(self.df["codigo_curso"].nunique()),
            "total_matriculas": int(len(self.df)),
            "evaluaciones_completas": int(len(notas)),
            "media": round(float(np.mean(notas)), 2),
            "mediana": round(float(p50), 2),
            "desv_estandar": round(float(np.std(notas, ddof=1)) if len(notas) > 1 else 0.0, 2),
            "varianza": round(float(np.var(notas, ddof=1)) if len(notas) > 1 else 0.0, 2),
            "minimo": round(float(np.min(notas)), 2),
            "maximo": round(float(np.max(notas)), 2),
            "p25": round(float(p25), 2),
            "p75": round(float(p75), 2),
            "p90": round(float(p90), 2),
            "iqr": round(float(p75 - p25), 2),
            "tasa_aprobacion": round((aprobados / len(notas)) * 100.0, 2),
            "total_aprobados": aprobados,
            "total_desaprobados": desaprobados,
            "total_retirados": int((self.df["estado_matricula"] == "Retirado").sum()),
        }

    def distribucion_notas_histograma(self) -> list[dict[str, Any]]:
        """Calcula frecuencias por rangos de la escala vigesimal UTP usando numpy.histogram."""
        notas = self.df_evaluados["nota_decimal"].to_numpy(dtype=float)
        bordes = [0.0, 7.0, 11.5, 14.0, 16.0, 18.0, 20.01]
        etiquetas = [
            "00.0 - 06.9 (Deficiente)",
            "07.0 - 11.4 (Desaprobado UTP)",
            "11.5 - 13.9 (Regular)",
            "14.0 - 15.9 (Bueno)",
            "16.0 - 17.9 (Sobresaliente)",
            "18.0 - 20.0 (Excelente)",
        ]
        if len(notas) == 0:
            return [{"rango": et, "cantidad": 0, "porcentaje": 0.0} for et in etiquetas]

        conteos, _ = np.histogram(notas, bins=bordes)
        total = len(notas)
        return [
            {
                "rango": etiqueta,
                "cantidad": int(cant),
                "porcentaje": round((int(cant) / total) * 100.0, 1),
            }
            for etiqueta, cant in zip(etiquetas, conteos)
        ]

    def orden_merito_estudiantes(self) -> pd.DataFrame:
        """Calcula el promedio ponderado por créditos y orden de mérito peruano con pandas."""
        if self.df_evaluados.empty:
            return pd.DataFrame()

        agrupado = (
            self.df_evaluados.groupby(
                ["codigo_estudiante", "nombre_completo", "carrera", "facultad", "sede", "ciclo"],
                as_index=False,
            )
            .agg(
                cursos_evaluados=("codigo_curso", "count"),
                creditos=("creditos", "sum"),
                suma_ponderada=("puntos_ponderados", "sum"),
                aprobados=("condicion", lambda s: int((s == "Aprobado").sum())),
                desaprobados=("condicion", lambda s: int((s == "Desaprobado").sum())),
                z_promedio=("z_score", "mean"),
            )
        )

        agrupado["promedio_ponderado"] = np.round(
            agrupado["suma_ponderada"] / agrupado["creditos"], 2
        )
        agrupado["z_promedio"] = np.round(agrupado["z_promedio"], 2)

        agrupado = agrupado.sort_values(
            by=["promedio_ponderado", "creditos", "nombre_completo"],
            ascending=[False, False, True],
        ).reset_index(drop=True)

        total = len(agrupado)
        agrupado["puesto"] = np.arange(1, total + 1)
        agrupado["merito"] = [
            clasificar_orden_merito(int(pos), total) for pos in agrupado["puesto"]
        ]
        return agrupado[
            [
                "puesto",
                "codigo_estudiante",
                "nombre_completo",
                "carrera",
                "sede",
                "ciclo",
                "creditos",
                "aprobados",
                "desaprobados",
                "promedio_ponderado",
                "z_promedio",
                "merito",
            ]
        ]

    def analisis_por_carrera(self) -> pd.DataFrame:
        """Rendimiento académico agregado por carrera y facultad."""
        if self.df_evaluados.empty:
            return pd.DataFrame()

        resumen = (
            self.df_evaluados.groupby(["facultad", "carrera"], as_index=False)
            .agg(
                estudiantes=("codigo_estudiante", "nunique"),
                matriculas=("id_matricula", "count"),
                promedio=("nota_decimal", "mean"),
                mediana=("nota_decimal", "median"),
                desv_est=("nota_decimal", "std"),
                tasa_aprobacion=("condicion", lambda s: (s == "Aprobado").mean() * 100.0),
            )
            .sort_values(by="promedio", ascending=False)
            .reset_index(drop=True)
        )
        for col in ("promedio", "mediana", "desv_est", "tasa_aprobacion"):
            resumen[col] = resumen[col].fillna(0.0).round(2)
        return resumen

    def analisis_por_sede(self) -> pd.DataFrame:
        """Comparativo de indicadores académicos entre sedes del Perú."""
        if self.df_evaluados.empty:
            return pd.DataFrame()

        resumen = (
            self.df_evaluados.groupby("sede", as_index=False)
            .agg(
                estudiantes=("codigo_estudiante", "nunique"),
                matriculas=("id_matricula", "count"),
                promedio=("nota_decimal", "mean"),
                desv_est=("nota_decimal", "std"),
                tasa_aprobacion=("condicion", lambda s: (s == "Aprobado").mean() * 100.0),
            )
            .sort_values(by="promedio", ascending=False)
            .reset_index(drop=True)
        )
        for col in ("promedio", "desv_est", "tasa_aprobacion"):
            resumen[col] = resumen[col].fillna(0.0).round(2)
        return resumen

    def analisis_por_curso(self) -> pd.DataFrame:
        """Identifica dificultad y tasas de desaprobación por asignatura ('cursos filtro')."""
        if self.df_evaluados.empty:
            return pd.DataFrame()

        resumen = (
            self.df_evaluados.groupby(["codigo_curso", "nombre_curso", "creditos"], as_index=False)
            .agg(
                inscritos=("codigo_estudiante", "count"),
                promedio=("nota_decimal", "mean"),
                desv_est=("nota_decimal", "std"),
                minima=("nota_decimal", "min"),
                maxima=("nota_decimal", "max"),
                tasa_aprobacion=("condicion", lambda s: (s == "Aprobado").mean() * 100.0),
            )
            .sort_values(by=["tasa_aprobacion", "promedio"], ascending=[True, True])
            .reset_index(drop=True)
        )
        for col in ("promedio", "desv_est", "minima", "maxima", "tasa_aprobacion"):
            resumen[col] = resumen[col].fillna(0.0).round(2)
        return resumen

    def matriz_correlacion_evaluaciones(self) -> pd.DataFrame:
        """Calcula la matriz de correlación de Pearson entre EC, EP, EF y Nota Final."""
        columnas = ["ec", "ep", "ef", "nota_decimal"]
        if self.df_evaluados.empty:
            return pd.DataFrame(columns=columnas)
        return self.df_evaluados[columnas].corr(method="pearson").round(3)

    def detectar_riesgo_academico(self) -> pd.DataFrame:
        """Detecta estudiantes en riesgo académico (promedio < 11 o >= 2 desaprobados)."""
        merito = self.orden_merito_estudiantes()
        if merito.empty:
            return merito
        riesgo = merito[
            (merito["promedio_ponderado"] < NOTA_MINIMA_APROBATORIA)
            | (merito["desaprobados"] >= 2)
        ].sort_values(by=["promedio_ponderado", "desaprobados"], ascending=[True, False])
        return riesgo.reset_index(drop=True)

    def resumen_comparativo_estudiante(self, codigo_estudiante: str) -> dict[str, Any]:
        """Compara el desempeño del estudiante conectado frente a su carrera, campus y la UTP."""
        cod = codigo_estudiante.strip().upper()
        merito_global = self.orden_merito_estudiantes()
        fila_est = merito_global[merito_global["codigo_estudiante"] == cod]

        if fila_est.empty:
            return {
                "tiene_notas": False,
                "puesto_utp": None,
                "total_utp": len(merito_global),
                "puesto_carrera": None,
                "total_carrera": 0,
                "merito": "Sin clasificar",
                "promedio_estudiante": None,
                "promedio_carrera": 0.0,
                "promedio_campus": 0.0,
                "promedio_utp": self.resumen_global()["media"],
                "percentil_estudiante": 0.0,
                "z_promedio": 0.0,
                "aprobados": 0,
                "desaprobados": 0,
                "en_riesgo": False,
            }

        reg = fila_est.iloc[0]
        carrera = str(reg["carrera"])
        sede = str(reg["sede"])
        prom_est = float(reg["promedio_ponderado"])

        merito_carrera = merito_global[merito_global["carrera"] == carrera].reset_index(drop=True)
        puesto_carrera = int(merito_carrera.index[merito_carrera["codigo_estudiante"] == cod][0]) + 1

        notas_carrera = self.df_evaluados.loc[
            self.df_evaluados["carrera"] == carrera, "nota_decimal"
        ].to_numpy(dtype=float)
        notas_campus = self.df_evaluados.loc[
            self.df_evaluados["sede"] == sede, "nota_decimal"
        ].to_numpy(dtype=float)
        promedios_todos = merito_global["promedio_ponderado"].to_numpy(dtype=float)

        percentil = float(np.mean(promedios_todos <= prom_est) * 100.0) if len(promedios_todos) else 0.0

        return {
            "tiene_notas": True,
            "puesto_utp": int(reg["puesto"]),
            "total_utp": len(merito_global),
            "puesto_carrera": puesto_carrera,
            "total_carrera": len(merito_carrera),
            "merito": str(reg["merito"]),
            "promedio_estudiante": prom_est,
            "promedio_carrera": round(float(np.mean(notas_carrera)), 2) if len(notas_carrera) else 0.0,
            "promedio_campus": round(float(np.mean(notas_campus)), 2) if len(notas_campus) else 0.0,
            "promedio_utp": self.resumen_global()["media"],
            "percentil_estudiante": round(percentil, 1),
            "z_promedio": float(reg["z_promedio"]),
            "aprobados": int(reg["aprobados"]),
            "desaprobados": int(reg["desaprobados"]),
            "en_riesgo": prom_est < NOTA_MINIMA_APROBATORIA or int(reg["desaprobados"]) >= 2,
        }

    def exportar_reportes_csv(self, directorio: Path = REPORTES_DIR) -> list[Path]:
        """Exporta datasets limpios y tablas resumen a CSV."""
        directorio.mkdir(parents=True, exist_ok=True)
        archivos: list[Path] = []

        ruta_limpio = directorio / "dataset_matriculas_limpio.csv"
        self.df.to_csv(ruta_limpio, index=False, encoding="utf-8-sig")
        archivos.append(ruta_limpio)

        ruta_merito = directorio / "orden_merito_estudiantes.csv"
        self.orden_merito_estudiantes().to_csv(ruta_merito, index=False, encoding="utf-8-sig")
        archivos.append(ruta_merito)

        ruta_carreras = directorio / "resumen_por_carrera.csv"
        self.analisis_por_carrera().to_csv(ruta_carreras, index=False, encoding="utf-8-sig")
        archivos.append(ruta_carreras)

        ruta_cursos = directorio / "resumen_por_curso.csv"
        self.analisis_por_curso().to_csv(ruta_cursos, index=False, encoding="utf-8-sig")
        archivos.append(ruta_cursos)

        return archivos
