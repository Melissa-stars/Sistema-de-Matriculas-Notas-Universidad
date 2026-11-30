"""Configuración general y reglas académicas de la Universidad Tecnológica del Perú (UTP)."""

from pathlib import Path
from typing import Final

# Rutas del proyecto
BASE_DIR: Final[Path] = Path(__file__).resolve().parent.parent
DATA_DIR: Final[Path] = BASE_DIR / "data"
REPORTES_DIR: Final[Path] = BASE_DIR / "reportes"

ARCHIVO_ESTUDIANTES: Final[Path] = DATA_DIR / "estudiantes.csv"
ARCHIVO_CURSOS: Final[Path] = DATA_DIR / "cursos.csv"
ARCHIVO_MATRICULAS: Final[Path] = DATA_DIR / "matriculas_notas.csv"
ARCHIVO_MATRICULAS_RAW: Final[Path] = DATA_DIR / "matriculas_raw_demo.csv"

# Información institucional oficial (UTP)
NOMBRE_UNIVERSIDAD: Final[str] = "Universidad Tecnológica del Perú (UTP)"
SIGLAS_UNIVERSIDAD: Final[str] = "UTP"
DOMINIO_CORREO: Final[str] = "utp.edu.pe"
PERIODO_ACTUAL: Final[str] = "2026-2"
PERIODO_DESCRIPCION: Final[str] = "2026 - Ciclo 2 Agosto"
MONEDA: Final[str] = "S/"

# Escala vigesimal UTP (Reglamento de Estudios de Pregrado UTP)
# Nota mínima aprobatoria: 12 (medio punto 0.5 a favor del estudiante -> 11.5 redondea a 12)
NOTA_MINIMA: Final[float] = 0.0
NOTA_MAXIMA: Final[float] = 20.0
NOTA_MINIMA_APROBATORIA: Final[int] = 12
UMBRAL_REDONDEO_APROBACION: Final[float] = 11.5
NOTA_MINIMA_SUSTITUTORIO: Final[float] = 7.0

# Pesos de evaluación (EC: Evaluación Continua/Prácticas, EP: Examen Parcial, EF: Examen Final)
PESOS_EVALUACION: Final[dict[str, float]] = {
    "ec": 0.40,
    "ep": 0.30,
    "ef": 0.30,
}

# Reglas de matrícula UTP (ciclo regular: mínimo 12 créditos para alumno regular, máx. 24)
MIN_CREDITOS_CICLO: Final[int] = 12
MAX_CREDITOS_CICLO: Final[int] = 24
CICLO_MINIMO: Final[int] = 1
CICLO_MAXIMO: Final[int] = 10
COSTO_POR_CREDITO_SOLES: Final[float] = 165.0

# Campus oficiales de la UTP a nivel nacional
SEDES_PERU: Final[tuple[str, ...]] = (
    "Lima Centro",
    "Lima Norte",
    "Lima Sur",
    "Lima Este - SJL",
    "Lima Este - Ate",
    "Arequipa",
    "Chiclayo",
    "Trujillo",
    "Piura",
    "Huancayo",
    "Ica",
    "Chimbote",
)

# Facultades y carreras profesionales oficiales de la UTP
FACULTADES_CARRERAS: Final[dict[str, tuple[str, ...]]] = {
    "Facultad de Ingeniería": (
        "Ingeniería de Sistemas e Informática",
        "Ingeniería Industrial",
    ),
    "Facultad de Administración y Negocios": (
        "Administración de Empresas",
        "Contabilidad",
    ),
    "Facultad de Derecho y Ciencias Humanas": (
        "Derecho",
        "Psicología",
    ),
}

CARRERA_A_FACULTAD: Final[dict[str, str]] = {
    carrera: facultad
    for facultad, carreras in FACULTADES_CARRERAS.items()
    for carrera in carreras
}

# Cursos publicados en el catálogo para cada carrera.
CURSOS_POR_CARRERA: Final[dict[str, tuple[str, ...]]] = {
    "Ingeniería de Sistemas e Informática": ("IS101", "IS201", "IS301", "IS401", "IS501", "II201", "EG101"),
    "Ingeniería Industrial": ("II101", "II201", "II301", "II401", "IS101", "AE101", "EG102"),
    "Administración de Empresas": ("AE101", "AE201", "AE301", "CF101", "II201", "EG101", "EG102"),
    "Contabilidad": ("CF101", "CF201", "CF301", "AE201", "AE301", "EG101", "EG102"),
    "Derecho": ("DE101", "DE201", "DE301", "AE101", "EG101", "EG102"),
    "Psicología": ("PS101", "PS201", "PS301", "II201", "EG101", "EG102"),
}

CICLOS_ROMANOS: Final[dict[int, str]] = {
    1: "I",
    2: "II",
    3: "III",
    4: "IV",
    5: "V",
    6: "VI",
    7: "VII",
    8: "VIII",
    9: "IX",
    10: "X",
}
