"""Punto de entrada del Sistema Universitario de Matrículas y Notas (Perú)."""

from __future__ import annotations

import sys

from sistema_universitario.interfaz.menu import MenuConsola
from sistema_universitario.servicios.gestion_academica import SistemaAcademico


def main() -> None:
    """Inicializa el sistema y ejecuta el menú interactivo en consola."""
    try:
        sistema = SistemaAcademico()
        menu = MenuConsola(sistema=sistema)
        menu.ejecutar()
    except KeyboardInterrupt:
        print("\nEjecución interrumpida por el usuario. ¡Hasta luego!")
        sys.exit(0)


if __name__ == "__main__":
    main()
