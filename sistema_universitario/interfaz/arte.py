"""Arte para la consola: logo en bloques, imágenes y animación de inicio (Rich).

Las imágenes se dibujan con el carácter "▀" (medio bloque): cada celda de la
consola muestra DOS píxeles (uno arriba y otro abajo), así que una imagen de
24 columnas ocupa 12 filas. Requiere Pillow (``pip install pillow``); si no
está instalado o no existe la imagen, el sistema funciona igual sin ella.
"""

from __future__ import annotations

import os
import random
import time
from functools import lru_cache
from pathlib import Path

from rich.console import Console
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn
from rich.text import Text

from sistema_universitario.config import (
    BASE_DIR,
    MAX_CREDITOS_CICLO,
    NOTA_MINIMA_SUSTITUTORIO,
    UMBRAL_REDONDEO_APROBACION,
)

# Reemplaza esta imagen por tu propia portada (PNG con fondo transparente se ve mejor).
RUTA_PORTADA: Path = BASE_DIR / "assets" / "portada.png"

# ---------------------------------------------------------------------------
# Logo "UTP+" con letras de bloque y degradado rojo institucional
# ---------------------------------------------------------------------------
_LETRAS: dict[str, tuple[str, ...]] = {
    "U": ("█   █", "█   █", "█   █", "█   █", " ███ "),
    "T": ("█████", "  █  ", "  █  ", "  █  ", "  █  "),
    "P": ("████ ", "█   █", "████ ", "█    ", "█    "),
    "+": ("     ", "  █  ", "█████", "  █  ", "     "),
}
_DEGRADADO: tuple[str, ...] = ("#FF6B6B", "#FF4D5E", "#F0264A", "#D50032", "#A8002A")


def logo_utp(texto: str = "UTP+") -> Text:
    """Devuelve el logo en letras grandes (5 filas) con degradado vertical."""
    filas = ["", "", "", "", ""]
    for letra in texto:
        molde = _LETRAS.get(letra.upper())
        if molde is None:
            continue
        for i, linea in enumerate(molde):
            filas[i] += linea + "  "
    logo = Text()
    for i, fila in enumerate(filas):
        logo.append(fila.rstrip() + ("\n" if i < len(filas) - 1 else ""), style=f"bold {_DEGRADADO[i]}")
    return logo


# ---------------------------------------------------------------------------
# Imágenes en la consola
# ---------------------------------------------------------------------------
@lru_cache(maxsize=8)
def imagen_a_texto(ruta: str, ancho: int = 24) -> Text | None:
    """Convierte una imagen en un ``Text`` de Rich usando medios bloques de color.

    Retorna ``None`` si Pillow no está disponible o la imagen no existe.
    """
    try:
        from PIL import Image
    except ImportError:
        return None

    archivo = Path(ruta)
    if not archivo.is_file():
        return None

    try:
        img = Image.open(archivo).convert("RGBA")
    except OSError:
        return None

    alto_px = max(2, int(round(img.height * ancho / img.width)))
    alto_px += alto_px % 2  # número par de filas de píxeles
    img = img.resize((ancho, alto_px), Image.LANCZOS)
    px = img.load()

    def visible(p: tuple[int, int, int, int]) -> bool:
        return p[3] >= 80

    def rgb(p: tuple[int, int, int, int]) -> str:
        return f"rgb({p[0]},{p[1]},{p[2]})"

    salida = Text(no_wrap=True)
    for y in range(0, alto_px, 2):
        for x in range(ancho):
            arriba, abajo = px[x, y], px[x, y + 1]
            if visible(arriba) and visible(abajo):
                salida.append("▀", style=f"{rgb(arriba)} on {rgb(abajo)}")
            elif visible(arriba):
                salida.append("▀", style=rgb(arriba))
            elif visible(abajo):
                salida.append("▄", style=rgb(abajo))
            else:
                salida.append(" ")
        if y + 2 < alto_px:
            salida.append("\n")
    return salida


def cargar_portada(ancho: int = 24) -> Text | None:
    """Imagen de portada del portal (``assets/portada.png``) o ``None`` si no se puede mostrar."""
    return imagen_a_texto(str(RUTA_PORTADA), ancho)


# ---------------------------------------------------------------------------
# Consejos del reglamento (pie de la pantalla de acceso)
# ---------------------------------------------------------------------------
def consejo_del_dia() -> str:
    consejos = (
        f"Una nota de {UMBRAL_REDONDEO_APROBACION} se redondea a 12 y aprueba el curso.",
        f"Puedes matricular hasta {MAX_CREDITOS_CICLO} créditos por ciclo.",
        f"El sustitutorio requiere un promedio regular de {NOTA_MINIMA_SUSTITUTORIO:.0f} o más.",
        "Evaluación: 40% continua, 30% parcial y 30% final.",
        "Usa el simulador para saber qué nota necesitas en el examen final.",
        "Revisa tu orden de mérito: Décimo, Quinto o Tercio Superior.",
    )
    return random.choice(consejos)


# ---------------------------------------------------------------------------
# Animación de arranque
# ---------------------------------------------------------------------------
def animacion_inicio(console: Console, pasos: tuple[str, ...] | None = None) -> None:
    """Barra de carga corta al abrir el portal.

    Se omite si la salida no es una terminal o si existe la variable de
    entorno ``UTP_SIN_ANIMACION`` (útil para pruebas automáticas).
    """
    if os.environ.get("UTP_SIN_ANIMACION") or not console.is_terminal:
        return

    pasos = pasos or (
        "Conectando con el campus virtual",
        "Cargando estudiantes y cursos",
        "Verificando reglamento de pregrado",
        "Preparando tu portal",
    )
    with Progress(
        SpinnerColumn(style="#D50032"),
        TextColumn("[bold white]{task.description}"),
        BarColumn(bar_width=28, complete_style="#D50032", finished_style="green"),
        TextColumn("[dim]{task.percentage:>3.0f}%"),
        console=console,
        transient=True,
    ) as progreso:
        tarea = progreso.add_task(pasos[0], total=len(pasos) * 10)
        for paso in pasos:
            progreso.update(tarea, description=paso)
            for _ in range(10):
                progreso.advance(tarea)
                time.sleep(0.02)
