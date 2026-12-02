"""Componentes visuales y paleta institucional UTP para el Portal del Estudiante en consola."""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any

from rich import box
from rich.align import Align
from rich.console import Console, Group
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
from sistema_universitario.interfaz.arte import cargar_portada, consejo_del_dia, logo_utp
from sistema_universitario.modelos.estudiante import Estudiante

console = Console()

ROJO_UTP = "#D50032"


def limpiar_pantalla() -> None:
    """Limpia la consola de forma compatible con Windows y Unix."""
    os.system("cls" if os.name == "nt" else "clear")


def pausar() -> None:
    """Espera a que el usuario presione Enter para continuar."""
    console.print()
    console.input("[dim]Presione [bold white]ENTER[/bold white] para continuar...[/dim]")


def _tarjeta(valor: str, etiqueta: str, color: str) -> Panel:
    """Tarjeta pequeña con un indicador grande y su etiqueta."""
    return Panel(
        Group(
            Align.center(f"[bold {color}]{valor}[/bold {color}]"),
            Align.center(f"[dim]{etiqueta}[/dim]"),
        ),
        border_style=color,
        box=box.ROUNDED,
        padding=(0, 1),
    )


def _fila_tarjetas(tarjetas: list[Panel]) -> Table:
    grilla = Table.grid(expand=True, padding=(0, 1))
    for _ in tarjetas:
        grilla.add_column(ratio=1)
    grilla.add_row(*tarjetas)
    return grilla


def mostrar_banner_acceso(total_estudiantes: int, total_cursos: int) -> None:
    """Portada del Portal del Estudiante UTP: ilustración, logo en bloques y tarjetas de resumen."""
    portada = cargar_portada(ancho=18) if console.width >= 90 else None

    derecha = Group(
        logo_utp(),
        Text(),
        Text(NOMBRE_UNIVERSIDAD, style="bold white"),
        Text("Portal del Estudiante — Sistema de Matrículas y Notas", style="bright_yellow"),
        Text(PERIODO_DESCRIPCION, style="dim"),
    )

    contenido = Table.grid(padding=(0, 4))
    if portada is not None:
        contenido.add_column(no_wrap=True, vertical="middle")
        contenido.add_column(vertical="middle")
        contenido.add_row(portada, derecha)
    else:
        contenido.add_column()
        contenido.add_row(derecha)

    console.print(
        Panel(
            Align.center(contenido),
            border_style=ROJO_UTP,
            box=box.DOUBLE_EDGE,
            padding=(0, 2),
            subtitle="[dim]Pregrado • Escala Vigesimal (0-20)[/dim]",
        )
    )
    console.print(
        _fila_tarjetas(
            [
                _tarjeta(str(total_estudiantes), "Estudiantes", "cyan"),
                _tarjeta(str(total_cursos), "Cursos", "magenta"),
                _tarjeta(str(NOTA_MINIMA_APROBATORIA), "Nota mínima", "green"),
                _tarjeta(str(MAX_CREDITOS_CICLO), "Máx. créditos", "yellow"),
            ]
        )
    )


def mostrar_pie_acceso() -> None:
    """Línea final con la fecha/hora actual y un consejo del reglamento."""
    ahora = datetime.now().strftime("%d/%m/%Y  %H:%M")
    console.print()
    console.print(Rule(f"[dim]{ahora}[/dim]", style="bright_black", align="right"))
    console.print(f"[bold {ROJO_UTP}]✦ Consejo:[/bold {ROJO_UTP}] [white]{consejo_del_dia()}[/white]")


def mostrar_banner_estudiante(
    estudiante: Estudiante,
    creditos: int,
    promedio_ponderado: float | None,
    merito: str,
    puesto_utp: int | None,
    aprobados: int,
    total_evaluados: int,
) -> None:
    """Cabecera personal del estudiante conectado con indicadores y barras de progreso."""
    portada = cargar_portada(ancho=12) if console.width >= 90 else None

    texto = Text()
    texto.append(f" {SIGLAS_UNIVERSIDAD}+ ", style=f"bold white on {ROJO_UTP}")
    texto.append(f"  {NOMBRE_UNIVERSIDAD}\n\n", style="bold white")
    texto.append(f"{estudiante.nombre_completo}\n", style="bold bright_yellow")
    texto.append(f"Código: {estudiante.codigo}\n", style="white")
    texto.append(
        f"{estudiante.carrera}  •  Ciclo {estudiante.ciclo_romano}\n"
        f"Campus {estudiante.sede}  •  {PERIODO_DESCRIPCION}",
        style="dim white",
    )

    contenido = Table.grid(padding=(0, 3))
    if portada is not None:
        contenido.add_column(no_wrap=True, vertical="middle")
        contenido.add_column(vertical="middle")
        contenido.add_row(portada, texto)
    else:
        contenido.add_column()
        contenido.add_row(texto)

    console.print(
        Panel(
            Align.center(contenido),
            border_style=ROJO_UTP,
            box=box.DOUBLE_EDGE,
            padding=(0, 2),
            subtitle=(
                f"[dim]Reglamento de Pregrado UTP • Escala Vigesimal (0-20) • "
                f"Nota Mínima Aprobatoria: {NOTA_MINIMA_APROBATORIA}[/dim]"
            ),
        )
    )

    prom_txt = (
        f"{promedio_ponderado:.2f} / 20" if promedio_ponderado is not None else "Sin notas"
    )
    puesto_txt = f"#{puesto_utp} • {merito}" if puesto_utp is not None else merito

    console.print(
        _fila_tarjetas(
            [
                _tarjeta(f"{creditos} / {MAX_CREDITOS_CICLO}", "Créditos Ciclo", "cyan"),
                _tarjeta(prom_txt, "Prom. Ponderado", "yellow"),
                _tarjeta(puesto_txt, "Orden de Mérito", "magenta"),
                _tarjeta(f"{aprobados} / {total_evaluados}", "Cursos Aprobados", "green"),
            ]
        )
    )

    barras = Table.grid(padding=(0, 2))
    barras.add_column(style="dim", no_wrap=True)
    barras.add_column()
    barras.add_column(justify="right", style="bold white", no_wrap=True)
    barras.add_row(
        "Créditos matriculados",
        barra_horizontal(creditos, MAX_CREDITOS_CICLO, 30, "cyan"),
        f"{creditos}/{MAX_CREDITOS_CICLO}",
    )
    if promedio_ponderado is not None:
        color = "green" if promedio_ponderado >= 16 else "yellow" if promedio_ponderado >= 12 else "red"
        barras.add_row(
            "Promedio ponderado",
            barra_horizontal(promedio_ponderado, 20, 30, color),
            f"{promedio_ponderado:.2f}",
        )
    if total_evaluados > 0:
        barras.add_row(
            "Cursos aprobados",
            barra_horizontal(aprobados, total_evaluados, 30, "green"),
            f"{aprobados}/{total_evaluados}",
        )
    console.print(Align.center(barras))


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
    """Dibuja un menú con insignias numeradas de color dentro de un Panel Rich."""
    tabla = Table(box=None, show_header=False, padding=(0, 2), expand=True)
    tabla.add_column("Opción", width=5, justify="center", no_wrap=True)
    tabla.add_column("Sección", width=36)
    tabla.add_column("Descripción")

    for clave, nombre, desc in opciones:
        estilo = "bold white on grey37" if clave == "0" else f"bold white on {ROJO_UTP}"
        tabla.add_row(
            Text(f" {clave} ", style=estilo),
            f"[bold white]{nombre}[/bold white]",
            f"[dim]{desc}[/dim]",
        )

    console.print(
        Panel(
            tabla,
            title=f"[bold {ROJO_UTP}]●[/bold {ROJO_UTP}] [bold white]{titulo}[/bold white]",
            subtitle="[dim]Escribe el número de la opción y presiona ENTER[/dim]",
            border_style="bright_black",
            box=box.ROUNDED,
            padding=(0, 1),
        )
    )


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
