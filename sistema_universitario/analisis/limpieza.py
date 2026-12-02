"""Pipeline de limpieza, validación y transformación de datos con pandas y numpy."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from sistema_universitario.config import (
    NOTA_MAXIMA,
    NOTA_MINIMA,
    NOTA_MINIMA_APROBATORIA,
    PESOS_EVALUACION,
)


@dataclass(frozen=True)
class ResultadoLimpieza:
    """Encapsula el DataFrame limpio y la auditoría completa del proceso de depuración."""

    dataframe: pd.DataFrame
    auditoria: dict[str, Any]


def limpiar_datos_matriculas(
    df_raw: pd.DataFrame,
    estrategia_nulos: str = "mediana_curso",
) -> ResultadoLimpieza:
    """Ejecuta un pipeline completo de limpieza y transformación sobre matrículas y notas.

    Etapas aplicadas:
      1. Normalización de identificadores y textos (trim, mayúsculas/título).
      2. Eliminación de duplicados exactos y por clave lógica (alumno, curso, periodo).
      3. Conversión numérica segura de notas (EC, EP, EF, sustitutorio).
      4. Detección y corrección de outliers fuera de la escala vigesimal peruana [0 - 20].
      5. Tratamiento de valores nulos/NSP en registros activos según estrategia elegida.
      6. Ingeniería de características vectorizada con numpy (sustitutorio, nota final,
         redondeo peruano 0.5 a favor, condición académica y nivel de rendimiento).
    """
    df = df_raw.copy()
    filas_iniciales = len(df)

    # 1. Normalización de texto y códigos
    textos_normalizados = 0
    for col in ("id_matricula", "codigo_estudiante", "codigo_curso", "periodo"):
        if col in df.columns:
            original = df[col].fillna("").astype(str)
            limpio = original.str.strip().str.upper()
            textos_normalizados += int((original != limpio).sum())
            df[col] = limpio

    if "estado_matricula" in df.columns:
        original_est = df["estado_matricula"].fillna("Matriculado").astype(str)
        limpio_est = original_est.str.strip().str.title()
        limpio_est = limpio_est.where(limpio_est.isin(["Matriculado", "Retirado"]), "Matriculado")
        textos_normalizados += int((original_est != limpio_est).sum())
        df["estado_matricula"] = limpio_est
    else:
        df["estado_matricula"] = "Matriculado"

    # 2. Eliminación de duplicados exactos y por clave compuesta
    antes_dup_exactos = len(df)
    df = df.drop_duplicates()
    duplicados_exactos = antes_dup_exactos - len(df)

    antes_dup_clave = len(df)
    df = df.drop_duplicates(subset=["codigo_estudiante", "codigo_curso", "periodo"], keep="first")
    duplicados_clave = antes_dup_clave - len(df)

    # 3. Conversión estricta a float (valores 'NSP', vacíos o texto se vuelven NaN)
    columnas_notas = ["ec", "ep", "ef", "sustitutorio"]
    for col in columnas_notas:
        if col not in df.columns:
            df[col] = np.nan
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # 4. Detección y saneamiento de valores atípicos fuera de [0, 20] usando numpy
    outliers_detectados = 0
    detalle_outliers: list[str] = []
    for col in columnas_notas:
        serie = df[col]
        mascara_outlier = serie.notna() & ((serie < NOTA_MINIMA) | (serie > NOTA_MAXIMA))
        cantidad = int(mascara_outlier.sum())
        if cantidad > 0:
            outliers_detectados += cantidad
            valores_ej = serie[mascara_outlier].tolist()[:4]
            detalle_outliers.append(f"{col.upper()}: {valores_ej}")
            df[col] = np.clip(serie, NOTA_MINIMA, NOTA_MAXIMA)

    # 5. Manejo de nulos en evaluaciones regulares (EC, EP, EF) para alumnos Matriculados
    mascara_activos = df["estado_matricula"] == "Matriculado"
    nulos_detectados = int(df.loc[mascara_activos, ["ec", "ep", "ef"]].isna().sum().sum())
    filas_eliminadas_nulos = 0

    if nulos_detectados > 0:
        if estrategia_nulos == "mediana_curso":
            for col in ("ec", "ep", "ef"):
                mediana_curso = df.loc[mascara_activos].groupby("codigo_curso")[col].transform("median")
                mediana_global = float(df.loc[mascara_activos, col].median())
                if np.isnan(mediana_global):
                    mediana_global = 12.0
                imputados = mediana_curso.fillna(mediana_global).round(1)
                df.loc[mascara_activos, col] = df.loc[mascara_activos, col].fillna(imputados)
        elif estrategia_nulos == "cero":
            for col in ("ec", "ep", "ef"):
                df.loc[mascara_activos, col] = df.loc[mascara_activos, col].fillna(0.0)
        elif estrategia_nulos == "eliminar":
            antes_elim = len(df)
            df = df.loc[~mascara_activos | df[["ec", "ep", "ef"]].notna().all(axis=1)].copy()
            filas_eliminadas_nulos = antes_elim - len(df)
        else:
            raise ValueError(
                f"Estrategia de nulos '{estrategia_nulos}' no reconocida. "
                "Use 'mediana_curso', 'cero' o 'eliminar'."
            )

    df = df.reset_index(drop=True)

    # 6. Ingeniería de características vectorizada con numpy (Reglamento Peruano)
    ec_arr = df["ec"].to_numpy(dtype=float)
    ep_arr = df["ep"].to_numpy(dtype=float)
    ef_arr = df["ef"].to_numpy(dtype=float)
    sust_arr = df["sustitutorio"].to_numpy(dtype=float)

    tiene_sust = ~np.isnan(sust_arr)
    ep_menor_o_igual = ep_arr <= ef_arr
    ep_efectivo = np.where(tiene_sust & ep_menor_o_igual & (sust_arr > ep_arr), sust_arr, ep_arr)
    ef_efectivo = np.where(tiene_sust & (~ep_menor_o_igual) & (sust_arr > ef_arr), sust_arr, ef_arr)

    nota_decimal = np.round(
        (ec_arr * PESOS_EVALUACION["ec"])
        + (ep_efectivo * PESOS_EVALUACION["ep"])
        + (ef_efectivo * PESOS_EVALUACION["ef"]),
        2,
    )
    nota_decimal = np.clip(nota_decimal, NOTA_MINIMA, NOTA_MAXIMA)

    # En registros retirados la nota final no aplica (NaN)
    es_retirado = (df["estado_matricula"] == "Retirado").to_numpy()
    nota_decimal = np.where(es_retirado, np.nan, nota_decimal)
    df["nota_decimal"] = nota_decimal

    # Redondeo universitario peruano (0.5 a favor del estudiante)
    nota_redondeada = np.where(np.isnan(nota_decimal), np.nan, np.floor(nota_decimal + 0.5))
    df["nota_final"] = pd.Series(nota_redondeada, index=df.index).astype("Int64")

    # Condición académica vectorizada (convertimos a arreglos bool puros para numpy.select)
    condiciones = [
        (df["estado_matricula"] == "Retirado").to_numpy(dtype=bool),
        df["nota_final"].isna().to_numpy(dtype=bool),
        (df["nota_final"] >= NOTA_MINIMA_APROBATORIA).fillna(False).to_numpy(dtype=bool),
    ]
    etiquetas = ["Retirado", "Pendiente", "Aprobado"]
    df["condicion"] = np.select(condiciones, etiquetas, default="Desaprobado")

    # Categorización por tramos vigesimales UTP (aprobatoria >= 12 -> umbral 11.5)
    df["nivel_rendimiento"] = pd.cut(
        df["nota_decimal"],
        bins=[-0.01, 11.49, 13.99, 15.99, 17.99, 20.01],
        labels=["En Riesgo", "Regular", "Bueno", "Sobresaliente", "Excelente"],
    ).astype(str)
    df.loc[df["nota_decimal"].isna(), "nivel_rendimiento"] = "Sin Nota"

    auditoria = {
        "filas_iniciales": filas_iniciales,
        "filas_finales": len(df),
        "duplicados_exactos_eliminados": duplicados_exactos,
        "duplicados_clave_eliminados": duplicados_clave,
        "textos_normalizados": textos_normalizados,
        "outliers_vigesimales_corregidos": outliers_detectados,
        "detalle_outliers": detalle_outliers,
        "nulos_evaluacion_tratados": nulos_detectados,
        "estrategia_nulos": estrategia_nulos,
        "filas_eliminadas_por_nulos": filas_eliminadas_nulos,
    }
    return ResultadoLimpieza(dataframe=df, auditoria=auditoria)


def construir_dataset_integrado(
    ruta_estudiantes: Path,
    ruta_cursos: Path,
    ruta_matriculas: Path,
    estrategia_nulos: str = "mediana_curso",
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Carga, limpia e integra las tablas CSV en un único DataFrame analítico enriquecido."""
    df_est = pd.read_csv(ruta_estudiantes, dtype={"codigo_estudiante": str, "dni": str})
    df_cur = pd.read_csv(ruta_cursos, dtype={"codigo_curso": str})
    df_mat_raw = pd.read_csv(ruta_matriculas, dtype={"codigo_estudiante": str, "codigo_curso": str})

    # Limpieza básica de dimensiones (estudiantes y cursos)
    df_est["codigo_estudiante"] = df_est["codigo_estudiante"].astype(str).str.strip().str.upper()
    df_est["dni"] = df_est["dni"].astype(str).str.strip().str.zfill(8)
    df_est["nombre_completo"] = (
        df_est["apellidos"].astype(str).str.strip() + ", " + df_est["nombres"].astype(str).str.strip()
    )
    df_est = df_est.drop_duplicates(subset=["codigo_estudiante"])

    df_cur["codigo_curso"] = df_cur["codigo_curso"].astype(str).str.strip().str.upper()
    df_cur["creditos"] = pd.to_numeric(df_cur["creditos"], errors="coerce").fillna(3).astype(int)
    df_cur = df_cur.drop_duplicates(subset=["codigo_curso"])

    resultado_limpieza = limpiar_datos_matriculas(df_mat_raw, estrategia_nulos=estrategia_nulos)
    df_mat = resultado_limpieza.dataframe

    # Integración relacional (Left Join sobre matrículas limpias)
    df_integrado = (
        df_mat.merge(
            df_est[
                [
                    "codigo_estudiante",
                    "dni",
                    "nombre_completo",
                    "carrera",
                    "facultad",
                    "ciclo",
                    "sede",
                ]
            ],
            on="codigo_estudiante",
            how="left",
        )
        .merge(
            df_cur[["codigo_curso", "nombre_curso", "creditos", "docente"]],
            on="codigo_curso",
            how="left",
        )
    )

    # Columnas derivadas para ponderación por créditos y estandarización estadística (Z-score)
    nota_float = df_integrado["nota_final"].astype(float)
    df_integrado["puntos_ponderados"] = nota_float * df_integrado["creditos"]

    notas_validas = df_integrado["nota_decimal"].dropna().to_numpy(dtype=float)
    if len(notas_validas) > 1 and float(np.std(notas_validas, ddof=1)) > 0:
        media = float(np.mean(notas_validas))
        desv = float(np.std(notas_validas, ddof=1))
        df_integrado["z_score"] = np.round((df_integrado["nota_decimal"] - media) / desv, 2)
    else:
        df_integrado["z_score"] = 0.0

    return df_integrado, resultado_limpieza.auditoria
