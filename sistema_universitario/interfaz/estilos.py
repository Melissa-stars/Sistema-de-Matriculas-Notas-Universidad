"""Componentes visuales y paleta institucional UTP para el Portal del Estudiante en consola."""

from __future__ import annotations

import os
from typing import Any

from rich import box
from rich.align import Align
from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.text import Text

from sistema_universitario.config import (
    MAX_CREDITOS_CICLO,
    NOMBRE_UNIVERSIDAD,
    NOTA_MINIMA_APROBATORIA,
    PERIODO_DESCRIPCION,
    SIGLAS_UNIVERSIDAD,
    UMBRAL_REDONDEO_APROBACION,
)
from sistema_universitario.modelos.estudiante import Estudiante

console = Console()


def limpiar_pantalla() -> None:
    """Limpia la consola de forma compatible con Windows y Unix."""
    os.system("cls" if os.name == "nt" else "clear")


def pausar() -> None:
    """Aclara que Enter continúa y vuelve al flujo anterior."""
    console.print()
    console.input(
        "[dim]Presiona [bold white]ENTER[/bold white] para volver a la pantalla anterior...[/dim]"
    )


def mostrar_banner_acceso(total_estudiantes: int, total_cursos: int) -> None:
    """Renderiza el encabezado institucional serio de acceso al Portal del Estudiante UTP."""
    titulo = Text()
    titulo.append(f"  {SIGLAS_UNIVERSIDAD}+  ", style="bold white on #D50032")
    titulo.append(f"  {NOMBRE_UNIVERSIDAD}\n", style="bold white")
    titulo.append(
        f"Portal del Estudiante — Sistema de Matrículas y Notas  |  {PERIODO_DESCRIPCION}",
        style="bright_yellow",
    )

    panel = Panel(
        Align.center(titulo),
        border_style="#D50032",
        box=box.DOUBLE_EDGE,
        padding=(1, 2),
        subtitle=(
            f"[dim]Pregrado • Escala Vigesimal (0-20) • Nota Aprobatoria: {NOTA_MINIMA_APROBATORIA} "
            f"• {total_estudiantes} Estudiantes • {total_cursos} Cursos[/dim]"
        ),
    )
    console.print(panel)


def mostrar_banner_estudiante(
    estudiante: Estudiante,
    creditos: int,
    promedio_ponderado: float | None,
    merito: str,
    puesto_utp: int | None,
    aprobados: int,
    total_evaluados: int,
) -> None:
    """Renderiza la cabecera personal del estudiante conectado y sus indicadores académicos."""
    titulo = Text()
    titulo.append(f"  {SIGLAS_UNIVERSIDAD}+  ", style="bold white on #D50032")
    titulo.append(f"  {NOMBRE_UNIVERSIDAD}\n", style="bold white")
    titulo.append(
        f"Estudiante: {estudiante.nombre_completo}  |  Código: {estudiante.codigo}\n",
        style="bold bright_yellow",
    )
    titulo.append(
        f"{estudiante.carrera}  •  Ciclo {estudiante.ciclo_romano}  •  "
        f"Campus {estudiante.sede}  •  {PERIODO_DESCRIPCION}",
        style="white",
    )

    console.print(
        Panel(
            Align.center(titulo),
            border_style="#D50032",
            box=box.DOUBLE_EDGE,
            padding=(1, 2),
            subtitle=(
                f"[dim]Reglamento de Pregrado UTP • Escala Vigesimal (0-20) • "
                f"Nota Mínima Aprobatoria: {NOTA_MINIMA_APROBATORIA}[/dim]"
            ),
        )
    )

    prom_txt = (
        f"[bold gold1]{promedio_ponderado:.2f} / 20[/bold gold1]"
        if promedio_ponderado is not None
        else "[dim]Sin notas[/dim]"
    )
    puesto_txt = f"#{puesto_utp} • {merito}" if puesto_utp is not None else merito

    grilla_kpi = Table.grid(expand=True, padding=(0, 1))
    for _ in range(4):
        grilla_kpi.add_column(ratio=1)
    grilla_kpi.add_row(
        Panel(
            Align.center(
                f"[bold cyan]{creditos} / {MAX_CREDITOS_CICLO}[/bold cyan]\n"
                "[dim]Créditos Ciclo[/dim]"
            ),
            border_style="cyan",
            box=box.ROUNDED,
        ),
        Panel(
            Align.center(f"{prom_txt}\n[dim]Prom. Ponderado[/dim]"),
            border_style="yellow",
            box=box.ROUNDED,
        ),
        Panel(
            Align.center(f"[bold magenta]{puesto_txt}[/bold magenta]\n[dim]Orden de Mérito[/dim]"),
            border_style="magenta",
            box=box.ROUNDED,
        ),
        Panel(
            Align.center(
                f"[bold green]{aprobados} / {total_evaluados}[/bold green]\n"
                "[dim]Cursos Aprobados[/dim]"
            ),
            border_style="green",
            box=box.ROUNDED,
        ),
    )
    console.print(grilla_kpi)


def mostrar_titulo_seccion(titulo: str, subtitulo: str = "") -> None:
    """Muestra un encabezado uniforme para cada vista del portal."""
    console.print()
    console.print(
        Rule(
            f"[bold #D50032]◆[/bold #D50032] [bold white]{titulo}[/bold white] [bold #D50032]◆[/bold #D50032]",
            style="#D50032",
        )
    )
    if subtitulo:
        console.print(Align.center(f"[dim]{subtitulo}[/dim]"))
    console.print()


def mostrar_exito(mensaje: str) -> None:
    console.print(
        Panel(
            f"[bold green]✔[/bold green] {mensaje}",
            border_style="green",
            box=box.ROUNDED,
            padding=(0, 2),
        )
    )


def mostrar_error(mensaje: str) -> None:
    console.print(
        Panel(
            f"[bold red]✖[/bold red] {mensaje}",
            border_style="red",
            box=box.ROUNDED,
            padding=(0, 2),
        )
    )


def mostrar_advertencia(mensaje: str) -> None:
    console.print(
        Panel(
            f"[bold yellow]▲[/bold yellow] {mensaje}",
            border_style="yellow",
            box=box.ROUNDED,
            padding=(0, 2),
        )
    )


def mostrar_info(titulo: str, mensaje: str) -> None:
    console.print(
        Panel(
            mensaje,
            title=f"[bold cyan]{titulo}[/bold cyan]",
            border_style="cyan",
            box=box.ROUNDED,
            padding=(1, 2),
        )
    )


def formatear_nota(valor: float | int | None, entero: bool = False) -> str:
    """Aplica semáforo cromático UTP (aprobatoria >= 12 / umbral 11.5) a una nota vigesimal."""
    if valor is None:
        return "[dim]--[/dim]"
    num = float(valor)
    texto = f"{int(round(num)):02d}" if entero else f"{num:05.2f}"
    if num >= 16.0:
        return f"[bold green]{texto}[/bold green]"
    if num >= UMBRAL_REDONDEO_APROBACION:
        return f"[bold yellow]{texto}[/bold yellow]"
    return f"[bold red]{texto}[/bold red]"


def formatear_condicion(condicion: str) -> str:
    estilos = {
        "Aprobado": "[bold green]Aprobado[/bold green]",
        "Desaprobado": "[bold red]Desaprobado[/bold red]",
        "Retirado": "[dim magenta]Retirado[/dim magenta]",
        "Pendiente": "[yellow]Pendiente[/yellow]",
    }
    return estilos.get(condicion, condicion)


def formatear_merito(merito: str) -> str:
    estilos = {
        "Décimo Superior": "[bold gold1]★ Décimo Superior[/bold gold1]",
        "Quinto Superior": "[bold cyan]◆ Quinto Superior[/bold cyan]",
        "Tercio Superior": "[bold green]● Tercio Superior[/bold green]",
        "Medio Superior": "[blue]Medio Superior[/blue]",
        "Regular": "[dim]Regular[/dim]",
    }
    return estilos.get(merito, merito)


def barra_horizontal(valor: float, maximo: float, ancho: int = 24, color: str = "cyan") -> str:
    """Genera una barra proporcional en caracteres bloque Unicode para gráficas en consola."""
    if maximo <= 0:
        return "[dim]" + ("░" * ancho) + "[/dim]"
    proporcion = max(0.0, min(1.0, valor / maximo))
    llenos = int(round(proporcion * ancho))
    vacios = ancho - llenos
    return f"[{color}]{'█' * llenos}[/{color}][dim]{'░' * vacios}[/dim]"


def crear_tabla_estandar(titulo: str, columnas: list[tuple[str, str, str]]) -> Table:
    """Crea una tabla Rich con estética institucional consistente."""
    tabla = Table(
        title=f"[bold white]{titulo}[/bold white]",
        box=box.ROUNDED,
        header_style="bold white on #262936",
        border_style="bright_black",
        row_styles=["none", "dim"],
        show_lines=False,
        expand=True,
    )
    for nombre, alineacion, estilo in columnas:
        tabla.add_column(nombre, justify=alineacion, style=estilo)  # type: ignore[arg-type]
    return tabla


def renderizar_menu_panel(titulo: str, opciones: list[tuple[str, str, str]]) -> None:
    """Dibuja un menú sobrio y legible dentro de un Panel Rich."""
    tabla = Table(box=None, show_header=False, padding=(0, 2), expand=True)
    tabla.add_column("Opción", width=6, justify="center")
    tabla.add_column("Sección", width=34)
    tabla.add_column("Descripción")

    for clave, nombre, desc in opciones:
        tabla.add_row(
            f"[bold bright_yellow]{clave}[/bold bright_yellow]",
            f"[bold white]{nombre}[/bold white]",
            f"[dim]{desc}[/dim]",
        )

    console.print(
        Panel(
            tabla,
            title=f"[bold #D50032]●[/bold #D50032] [bold white]{titulo}[/bold white]",
            border_style="bright_black",
            box=box.ROUNDED,
            padding=(1, 1),
        )
    )
    opcion_volver = next((opcion for opcion in opciones if opcion[0] == "0"), None)
    if opcion_volver:
        etiqueta = opcion_volver[1].lower()
        if "volver" in etiqueta or "regresar" in etiqueta:
            ayuda = "[bold yellow]0[/bold yellow] = volver al menú anterior"
        else:
            ayuda = "[bold yellow]0[/bold yellow] = salir o cerrar sesión"
        console.print(f"[dim]Escribe el número de una opción • {ayuda}[/dim]\n")


def imprimir_fila_kv(pares: list[tuple[str, Any]], titulo: str) -> None:
    """Renderiza pares indicador-valor en una tabla formal."""
    tabla = Table(
        title=f"[bold white]{titulo}[/bold white]",
        box=box.SIMPLE_HEAVY,
        show_header=True,
        header_style="bold cyan",
        expand=True,
    )
    tabla.add_column("Indicador", style="white")
    tabla.add_column("Valor", justify="right", style="bold bright_yellow")
    for k, v in pares:
        tabla.add_row(str(k), str(v))
    console.print(tabla)
