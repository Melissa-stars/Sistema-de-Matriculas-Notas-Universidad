"""Portal del Estudiante UTP en consola: Matrículas, Notas y Rendimiento Académico."""

from __future__ import annotations

from rich import box
from rich.columns import Columns
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table

from sistema_universitario.analisis.estadisticas import AnalizadorAcademico
from sistema_universitario.config import (
    ARCHIVO_MATRICULAS,
    ARCHIVO_MATRICULAS_RAW,
    CARRERA_A_FACULTAD,
    COSTO_POR_CREDITO_SOLES,
    CURSOS_POR_CARRERA,
    MAX_CREDITOS_CICLO,
    MIN_CREDITOS_CICLO,
    MONEDA,
    NOTA_MINIMA_APROBATORIA,
    PERIODO_ACTUAL,
    PERIODO_DESCRIPCION,
    SEDES_PERU,
)
from sistema_universitario.funcional.calculos import (
    calcular_nota_necesaria_ef,
    calcular_promedio_vigesimal,
)
from sistema_universitario.funcional.reglas_peru import redondear_nota_peru
from sistema_universitario.interfaz.estilos import (
    barra_horizontal,
    console,
    crear_tabla_estandar,
    formatear_condicion,
    formatear_merito,
    formatear_nota,
    imprimir_fila_kv,
    limpiar_pantalla,
    mostrar_advertencia,
    mostrar_banner_acceso,
    mostrar_banner_estudiante,
    mostrar_error,
    mostrar_exito,
    mostrar_info,
    mostrar_titulo_seccion,
    pausar,
    renderizar_menu_panel,
)
from sistema_universitario.modelos.estudiante import Estudiante
from sistema_universitario.servicios.gestion_academica import SistemaAcademico


class MenuConsola:
    """Controlador de consola del Portal del Estudiante de la UTP."""

    def __init__(self, sistema: SistemaAcademico | None = None) -> None:
        self.sistema = sistema or SistemaAcademico()
        self.estudiante_actual: Estudiante | None = None

    def _obtener_analizador(
        self, usar_actas_externas: bool = False, estrategia_nulos: str = "mediana_curso"
    ) -> AnalizadorAcademico:
        ruta_mat = ARCHIVO_MATRICULAS_RAW if usar_actas_externas else ARCHIVO_MATRICULAS
        return AnalizadorAcademico.desde_archivos(
            ruta_estudiantes=self.sistema.repositorio.ruta_estudiantes,
            ruta_cursos=self.sistema.repositorio.ruta_cursos,
            ruta_matriculas=ruta_mat,
            estrategia_nulos=estrategia_nulos,
        )

    @staticmethod
    def _pedir_texto(mensaje: str, *, obligatorio: bool = True, defecto: str | None = None) -> str:
        """Solicita texto limpio y vuelve a preguntar si falta un dato requerido."""
        while True:
            opciones_prompt = {"default": defecto} if defecto is not None else {}
            if not obligatorio and defecto is None:
                opciones_prompt["default"] = ""
            valor = Prompt.ask(f"[bold cyan]{mensaje}[/bold cyan]", **opciones_prompt)
            limpio = " ".join(valor.strip().split())
            if limpio or not obligatorio:
                return limpio
            mostrar_error("Este dato es obligatorio. Escriba un valor para continuar.")

    @classmethod
    def _pedir_dni(cls, mensaje: str = "DNI (8 dígitos)", defecto: str | None = None) -> str:
        while True:
            dni = cls._pedir_texto(mensaje, defecto=defecto)
            if dni.isdigit() and len(dni) == 8:
                return dni
            mostrar_error("El DNI debe contener exactamente 8 dígitos, sin espacios ni guiones.")

    @classmethod
    def _pedir_identificador(cls, mensaje: str = "Código UTP o DNI") -> str:
        while True:
            identificador = cls._pedir_texto(mensaje).upper()
            if (identificador.startswith("U") and len(identificador) >= 6) or (
                identificador.isdigit() and len(identificador) == 8
            ):
                return identificador
            mostrar_error("Ingrese un código UTP válido (ej. U24201001) o un DNI de 8 dígitos.")

    @staticmethod
    def _pedir_entero(mensaje: str, minimo: int, maximo: int, defecto: int | None = None) -> int:
        while True:
            valor_str = Prompt.ask(
                f"[bold cyan]{mensaje}[/bold cyan]",
                default=str(defecto) if defecto is not None else None,
            )
            try:
                num = int(valor_str.strip())
                if minimo <= num <= maximo:
                    return num
                mostrar_error(f"Ingrese un número entero entre {minimo} y {maximo}.")
            except ValueError:
                mostrar_error("Debe ingresar un número entero válido.")

    @staticmethod
    def _pedir_nota_opcional(mensaje: str, actual: float | None = None) -> float | None:
        etiqueta_actual = f" [dim](actual: {actual})[/dim]" if actual is not None else ""
        while True:
            texto = Prompt.ask(
                f"[bold cyan]{mensaje}[/bold cyan]{etiqueta_actual} [dim](0-20, Enter para omitir)[/dim]",
                default="",
            ).strip()
            if not texto:
                return None
            try:
                nota = float(texto.replace(",", "."))
                if 0.0 <= nota <= 20.0:
                    return round(nota, 2)
                mostrar_error("La calificación debe encontrarse en la escala vigesimal (0 a 20).")
            except ValueError:
                mostrar_error("Ingrese un valor numérico válido (ej. 14.5).")

    @staticmethod
    def _pedir_nota_obligatoria(mensaje: str) -> float:
        while True:
            nota = MenuConsola._pedir_nota_opcional(mensaje)
            if nota is not None:
                return nota
            mostrar_error("Este campo es obligatorio para realizar el cálculo.")

    @staticmethod
    def _elegir_de_lista(titulo: str, opciones: list[str]) -> str:
        if not opciones:
            raise ValueError("No hay opciones disponibles para mostrar.")
        tabla = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
        tabla.add_column("#", style="bold yellow", width=4)
        tabla.add_column("Opción", style="white")
        for idx, item in enumerate(opciones, start=1):
            tabla.add_row(str(idx), item)
        console.print(Panel(tabla, title=f"[bold cyan]{titulo}[/bold cyan]", border_style="cyan"))
        indice = MenuConsola._pedir_entero("Seleccione una opción", 1, len(opciones))
        return opciones[indice - 1]

    # ==================== FLUJO PRINCIPAL ====================
    def ejecutar(self) -> None:
        """Inicia la aplicación en la pantalla de acceso estudiantil."""
        while True:
            if self.estudiante_actual is None:
                continuar = self._pantalla_acceso()
                if not continuar:
                    self.sistema.guardar_todo()
                    console.print()
                    mostrar_exito("Sesión finalizada correctamente. ¡Hasta pronto!")
                    break
            else:
                salir_total = self._menu_portal_estudiante()
                if salir_total:
                    self.sistema.guardar_todo()
                    console.print()
                    mostrar_exito("Sesión cerrada y registros guardados correctamente. ¡Hasta pronto!")
                    break

    # ==================== PANTALLA DE ACCESO ESTUDIANTIL ====================
    def _pantalla_acceso(self) -> bool:
        limpiar_pantalla()
        mostrar_banner_acceso(
            total_estudiantes=len(self.sistema.estudiantes),
            total_cursos=len(self.sistema.cursos),
        )
        console.print()
        renderizar_menu_panel(
            "ACCESO AL PORTAL DEL ESTUDIANTE UTP",
            [
                ("1", "Iniciar Sesión (Código UTP o DNI)", "Ingresar con tu código (ej. U24201001) o DNI de 8 dígitos"),
                ("2", "Consultar Directorio de Estudiantes", "Visualizar los estudiantes registrados y seleccionar una cuenta"),
                ("3", "Registro de Nuevo Estudiante", "Crear ficha académica UTP para nuevo ingreso"),
                ("0", "Salir del Sistema", "Cerrar la aplicación"),
            ],
        )

        opcion = Prompt.ask(
            "\n[bold bright_yellow]➤ Seleccione una opción[/bold bright_yellow]",
            choices=["0", "1", "2", "3"],
            default="1",
        )
        if opcion == "0":
            return False
        if opcion == "1":
            self._iniciar_sesion_ui()
        elif opcion == "2":
            self._directorio_estudiantes_ui()
        elif opcion == "3":
            self._registrar_estudiante_ui()
        return True

    def _iniciar_sesion_ui(self) -> None:
        mostrar_titulo_seccion(
            "INICIO DE SESIÓN DEL ESTUDIANTE",
            "Ingrese su Código UTP (ej. U24201001) o su DNI (8 dígitos)",
        )
        identificador = self._pedir_identificador()

        est = self.sistema.obtener_estudiante(identificador)
        if est is None:
            coincidencias = [e for e in self.sistema.estudiantes if e.dni == identificador]
            est = coincidencias[0] if coincidencias else None

        if est is None:
            mostrar_error(
                f"No se encontró ningún estudiante con el código o DNI '{identificador}'. "
                "Puede consultar el directorio en la opción 2."
            )
            pausar()
            return

        self.estudiante_actual = est
        mostrar_exito(f"Bienvenido(a), [bold white]{est.nombre_completo}[/bold white] ({est.codigo}).")

    def _directorio_estudiantes_ui(self, por_pagina: int = 12) -> None:
        lista = self.sistema.estudiantes
        total_paginas = max(1, (len(lista) + por_pagina - 1) // por_pagina)
        pagina = 1

        while True:
            limpiar_pantalla()
            inicio = (pagina - 1) * por_pagina
            sublista = lista[inicio : inicio + por_pagina]

            tabla = crear_tabla_estandar(
                f"Directorio de Estudiantes UTP ({len(lista)} registros) — Página {pagina}/{total_paginas}",
                [
                    ("Código UTP", "center", "bold cyan"),
                    ("DNI", "center", "white"),
                    ("Apellidos y Nombres", "left", "bold white"),
                    ("Carrera Profesional", "left", "bright_white"),
                    ("Ciclo", "center", "yellow"),
                    ("Campus", "center", "magenta"),
                ],
            )
            for est in sublista:
                tabla.add_row(
                    est.codigo,
                    est.dni,
                    est.nombre_completo,
                    est.carrera,
                    est.ciclo_romano,
                    est.sede,
                )
            console.print(tabla)

            accion = Prompt.ask(
                "\n[dim][I] Ingresar con un código | [S] Siguiente | [A] Anterior | [Q] Volver[/dim]",
                choices=["i", "I", "s", "S", "a", "A", "q", "Q"],
                default="i",
            ).lower()
            if accion == "i":
                cod = Prompt.ask("[bold cyan]Código UTP para iniciar sesión[/bold cyan]").strip()
                est = self.sistema.obtener_estudiante(cod)
                if est:
                    self.estudiante_actual = est
                    return
                mostrar_error(f"El código '{cod}' no existe.")
                pausar()
            elif accion == "s" and pagina < total_paginas:
                pagina += 1
            elif accion == "a" and pagina > 1:
                pagina -= 1
            elif accion == "q":
                return

    def _registrar_estudiante_ui(self) -> None:
        limpiar_pantalla()
        mostrar_titulo_seccion(
            "REGISTRO DE FICHA DE ESTUDIANTE UTP",
            "Complete sus datos personales y académicos para generar su código UTP",
        )
        try:
            dni = self._pedir_dni()
            nombres = self._pedir_texto("Nombres")
            apellidos = self._pedir_texto("Apellidos")
            carrera = self._elegir_de_lista("Carrera Profesional UTP", list(CARRERA_A_FACULTAD.keys()))
            ciclo = self._pedir_entero("Ciclo académico de ingreso (1 al 10)", 1, 10, defecto=1)
            sede = self._elegir_de_lista("Campus UTP", list(SEDES_PERU))

            estudiante = self.sistema.registrar_estudiante(
                dni=dni,
                nombres=nombres,
                apellidos=apellidos,
                carrera=carrera,
                ciclo=ciclo,
                sede=sede,
            )
            mostrar_exito(
                f"Ficha de estudiante creada exitosamente:\n"
                f"  • Código UTP asignado: [bold cyan]{estudiante.codigo}[/bold cyan]\n"
                f"  • Correo institucional: [white]{estudiante.correo}[/white]\n"
                f"  • Carrera y Campus: {estudiante.carrera} — {estudiante.sede}"
            )
            if Confirm.ask("¿Desea ingresar al portal con esta cuenta ahora?", default=True):
                self.estudiante_actual = estudiante
                return
        except ValueError as err:
            mostrar_error(str(err))
        pausar()

    # ==================== MENÚ PRINCIPAL DEL ESTUDIANTE ====================
    def _menu_portal_estudiante(self) -> bool:
        assert self.estudiante_actual is not None
        est = self.estudiante_actual

        limpiar_pantalla()
        boleta = self.sistema.obtener_boleta_estudiante(est.codigo, periodo=PERIODO_ACTUAL)
        analizador = self._obtener_analizador()
        comp = analizador.resumen_comparativo_estudiante(est.codigo)

        total_evaluados = comp["aprobados"] + comp["desaprobados"]
        mostrar_banner_estudiante(
            estudiante=est,
            creditos=boleta["total_creditos"],
            promedio_ponderado=boleta["promedio_ponderado"],
            merito=comp["merito"],
            puesto_utp=comp["puesto_utp"],
            aprobados=comp["aprobados"],
            total_evaluados=total_evaluados,
        )
        console.print()
        renderizar_menu_panel(
            "MENÚ PRINCIPAL DEL ESTUDIANTE",
            [
                ("1", "Mi Matrícula Académica", f"Mis cursos inscritos, matricular (máx. {MAX_CREDITOS_CICLO} cr.), retiros y malla"),
                ("2", "Mis Notas y Evaluaciones", "Boleta oficial UTP, registro de notas, sustitutorio y simulador"),
                ("3", "Mi Rendimiento y Orden de Mérito", "Comparativo con mi carrera/campus, ranking y alerta SAE"),
                ("4", "Estado de Cuenta y Pensiones (S/)", "Cálculo de inversión semestral y cuotas por créditos matriculados"),
                ("5", "Validación de Actas Académicas", "Verificación de integridad, duplicados y consistencia de registros"),
                ("6", "Mi Perfil y Datos Personales", "Ver o corregir nombres, apellidos, DNI, carrera, ciclo o campus"),
                ("7", "Cambiar de Estudiante", "Cerrar sesión actual para ingresar con otro código UTP"),
                ("0", "Cerrar Sesión y Salir", "Guardar información y salir del portal"),
            ],
        )

        opcion = Prompt.ask(
            "\n[bold bright_yellow]➤ Seleccione una opción[/bold bright_yellow]",
            choices=["0", "1", "2", "3", "4", "5", "6", "7"],
            default="1",
        )
        if opcion == "0":
            return True
        if opcion == "1":
            self._submenu_matricula()
        elif opcion == "2":
            self._submenu_notas()
        elif opcion == "3":
            self._submenu_rendimiento()
        elif opcion == "4":
            self._vista_estado_cuenta()
        elif opcion == "5":
            self._vista_validacion_actas()
        elif opcion == "6":
            self._vista_editar_perfil()
        elif opcion == "7":
            self.estudiante_actual = None
        return False

    # ==================== 1. MI MATRÍCULA ACADÉMICA ====================
    def _submenu_matricula(self) -> None:
        assert self.estudiante_actual is not None
        est = self.estudiante_actual

        while True:
            limpiar_pantalla()
            boleta = self.sistema.obtener_boleta_estudiante(est.codigo, periodo=PERIODO_ACTUAL)
            mostrar_titulo_seccion(
                "MI MATRÍCULA ACADÉMICA",
                f"{est.nombre_completo} ({est.codigo}) • Créditos inscritos: {boleta['total_creditos']}/{MAX_CREDITOS_CICLO}",
            )
            renderizar_menu_panel(
                "GESTIÓN DE MATRÍCULA",
                [
                    ("1", "Ver mis cursos matriculados", f"Resumen de carga académica en {PERIODO_DESCRIPCION}"),
                    ("2", "Matricularme en una asignatura", f"Elegir cursos del catálogo UTP (máx. {MAX_CREDITOS_CICLO} créditos)"),
                    ("3", "Catálogo de mi carrera", "Elegir cursos de tu carrera hasta el ciclo que cursas"),
                    ("4", "Retirar una asignatura", "Registrar retiro oficial de curso en el periodo actual"),
                    ("5", "Consultar plan de estudios UTP", "Explorar asignaturas, créditos, docentes y prerequisitos"),
                    ("6", "Consultar prerequisitos de un curso", "Ver la ruta completa de prerequisitos exigidos por la malla UTP"),
                    ("0", "Volver al Menú Principal", "Regresar al menú del estudiante"),
                ],
            )
            op = Prompt.ask(
                "\n[bold bright_yellow]➤ Opción[/bold bright_yellow]",
                choices=["0", "1", "2", "3", "4", "5", "6"],
                default="1",
            )
            if op == "0":
                break
            if op == "1":
                self._vista_mis_cursos()
            elif op == "2":
                self._matricular_curso_estudiante_ui()
            elif op == "3":
                self._registrar_curso_propio_ui()
            elif op == "4":
                self._retirar_curso_estudiante_ui()
            elif op == "5":
                self._vista_plan_estudios()
            elif op == "6":
                self._vista_cadena_prerequisitos()

    def _vista_mis_cursos(self) -> None:
        assert self.estudiante_actual is not None
        est = self.estudiante_actual
        boleta = self.sistema.obtener_boleta_estudiante(est.codigo, periodo=PERIODO_ACTUAL)

        limpiar_pantalla()
        mostrar_titulo_seccion("CONSTANCIA DE MATRÍCULA", f"{est.nombre_completo} • {PERIODO_DESCRIPCION}")
        if not boleta["cursos"]:
            mostrar_advertencia("Aún no cuenta con asignaturas matriculadas en este periodo.")
            pausar()
            return

        tabla = crear_tabla_estandar(
            f"Asignaturas Inscritas ({boleta['total_creditos']} créditos activos)",
            [
                ("ID Matrícula", "center", "dim"),
                ("Código", "center", "bold cyan"),
                ("Asignatura", "left", "bold white"),
                ("Créditos", "center", "yellow"),
                ("Docente", "left", "white"),
                ("Estado", "center", "white"),
            ],
        )
        for item in boleta["cursos"]:
            curso = self.sistema.obtener_curso(item["codigo_curso"])
            docente = curso.docente if curso else "-"
            estado_fmt = (
                "[bold green]Matriculado[/bold green]"
                if item["estado_matricula"] == "Matriculado"
                else "[dim magenta]Retirado[/dim magenta]"
            )
            tabla.add_row(
                item["id_matricula"],
                item["codigo_curso"],
                item["nombre_curso"],
                str(item["creditos"]),
                docente,
                estado_fmt,
            )
        console.print(tabla)

        condicion_regular = (
            "[bold green]Alumno Regular[/bold green]"
            if boleta["total_creditos"] >= MIN_CREDITOS_CICLO
            else "[bold yellow]Carga Mínima (< 12 créditos)[/bold yellow]"
        )
        mostrar_info(
            "Resumen de Carga Académica UTP",
            f"• Créditos activos: [bold cyan]{boleta['total_creditos']}[/bold cyan] / {MAX_CREDITOS_CICLO}\n"
            f"• Créditos disponibles para agregar: [bold white]{MAX_CREDITOS_CICLO - boleta['total_creditos']}[/bold white]\n"
            f"• Condición de matrícula: {condicion_regular}",
        )
        pausar()

    def _matricular_curso_estudiante_ui(self) -> None:
        assert self.estudiante_actual is not None
        est = self.estudiante_actual
        boleta = self.sistema.obtener_boleta_estudiante(est.codigo, periodo=PERIODO_ACTUAL)
        inscritos = {
            c["codigo_curso"]
            for c in boleta["cursos"]
            if c["estado_matricula"] == "Matriculado"
        }

        disponibles = [c for c in self.sistema.cursos if c.codigo not in inscritos]
        disponibles_fac = [c for c in disponibles if c.facultad == est.facultad]
        otros = [c for c in disponibles if c.facultad != est.facultad]
        ordenados = disponibles_fac + otros
        evaluacion_logica = self.sistema.evaluar_reglas_estudiante(est.codigo, periodo=PERIODO_ACTUAL)
        bloqueados = evaluacion_logica["cursos_bloqueados"]

        limpiar_pantalla()
        mostrar_titulo_seccion(
            "MATRÍCULA EN NUEVA ASIGNATURA",
            f"Créditos actuales: {boleta['total_creditos']} / {MAX_CREDITOS_CICLO} • Facultad: {est.facultad}",
        )
        if not ordenados:
            mostrar_advertencia("No quedan asignaturas disponibles para matricular.")
            pausar()
            return

        tabla = crear_tabla_estandar(
            "Asignaturas Disponibles para Matrícula",
            [
                ("Código", "center", "bold cyan"),
                ("Asignatura", "left", "bold white"),
                ("Cr.", "center", "yellow"),
                ("Ciclo", "center", "white"),
                ("Facultad", "left", "dim"),
                ("Habilitación / Prerequisito", "left", "white"),
            ],
        )
        for c in ordenados:
            if c.codigo in bloqueados:
                faltante = bloqueados[c.codigo]["prerequisito_directo"]
                estado_hab = f"[yellow]Requiere aprobar {faltante}[/yellow]"
            else:
                estado_hab = "[bold green]✔ Habilitado[/bold green]"
            tabla.add_row(c.codigo, c.nombre, str(c.creditos), c.ciclo_romano, c.facultad, estado_hab)
        console.print(tabla)

        cod_curso = Prompt.ask(
            "\n[bold cyan]Ingrese código del curso a matricular (Enter para cancelar)[/bold cyan]",
            default="",
        ).strip()
        if not cod_curso:
            return

        try:
            mat = self.sistema.matricular_estudiante(est.codigo, cod_curso, PERIODO_ACTUAL)
            curso = self.sistema.obtener_curso(mat.codigo_curso)
            nombre_curso = curso.nombre if curso else mat.codigo_curso
            mostrar_exito(
                f"Matrícula confirmada ({mat.id_matricula}): "
                f"[bold white]{mat.codigo_curso} - {nombre_curso}[/bold white] en {PERIODO_DESCRIPCION}."
            )
        except ValueError as err:
            mostrar_error(str(err))
        pausar()

    def _registrar_curso_propio_ui(self) -> None:
        assert self.estudiante_actual is not None
        est = self.estudiante_actual
        limpiar_pantalla()
        mostrar_titulo_seccion(
            "CATÁLOGO DE ASIGNATURAS PARA MI CARRERA",
            f"{est.carrera} • Ciclo actual: {est.ciclo_romano} ({est.ciclo}) • También puedes revisar ciclos anteriores",
        )
        codigos = set(CURSOS_POR_CARRERA.get(est.carrera, ()))
        boleta = self.sistema.obtener_boleta_estudiante(est.codigo, periodo=PERIODO_ACTUAL)
        activos = {
            curso["codigo_curso"]
            for curso in boleta["cursos"]
            if curso["estado_matricula"] == "Matriculado"
        }
        catalogo = sorted(
            (
                curso for curso in self.sistema.cursos
                if curso.codigo in codigos and curso.ciclo <= est.ciclo and curso.codigo not in activos
            ),
            key=lambda curso: (curso.ciclo, curso.codigo),
        )
        if not catalogo:
            mostrar_advertencia(
                "No hay cursos disponibles para tu carrera y ciclo en este momento. "
                "Puedes consultar el catálogo general o coordinación académica."
            )
            pausar()
            return

        tabla = crear_tabla_estandar(
            f"Cursos disponibles • {len(catalogo)} opciones",
            [
                ("N°", "center", "bold yellow"),
                ("Código", "center", "bold cyan"),
                ("Asignatura", "left", "bold white"),
                ("Ciclo", "center", "yellow"),
                ("Créditos", "center", "white"),
                ("Prerequisito", "center", "dim"),
            ],
        )
        for indice, curso in enumerate(catalogo, start=1):
            tabla.add_row(
                str(indice), curso.codigo, curso.nombre, curso.ciclo_romano,
                str(curso.creditos), curso.prerequisito or "Sin prerequisito",
            )
        console.print(tabla)
        console.print("[dim]Elige un número para matricularte o escribe 0 para volver.[/dim]")
        seleccion = self._pedir_entero("Curso a elegir", 0, len(catalogo), defecto=0)
        if seleccion == 0:
            return

        curso = catalogo[seleccion - 1]
        if not Confirm.ask(
            f"¿Deseas matricularte en [bold cyan]{curso.codigo} - {curso.nombre}[/bold cyan]?",
            default=True,
        ):
            mostrar_info("Selección cancelada", "No se registró ninguna matrícula.")
            pausar()
            return
        try:
            matricula = self.sistema.matricular_estudiante(est.codigo, curso.codigo, PERIODO_ACTUAL)
            mostrar_exito(
                f"Matrícula confirmada ({matricula.id_matricula}) en "
                f"[bold white]{curso.codigo} - {curso.nombre}[/bold white]."
            )
        except ValueError as err:
            mostrar_error(str(err))
        pausar()

    def _retirar_curso_estudiante_ui(self) -> None:
        assert self.estudiante_actual is not None
        est = self.estudiante_actual
        boleta = self.sistema.obtener_boleta_estudiante(est.codigo, periodo=PERIODO_ACTUAL)
        activos = [c for c in boleta["cursos"] if c["estado_matricula"] == "Matriculado"]

        limpiar_pantalla()
        mostrar_titulo_seccion("RETIRO DE ASIGNATURA", f"Periodo {PERIODO_DESCRIPCION}")
        if not activos:
            mostrar_advertencia("No tiene asignaturas activas disponibles para retiro.")
            pausar()
            return

        tabla = crear_tabla_estandar(
            "Mis Asignaturas Activas",
            [
                ("ID Matrícula", "center", "bold cyan"),
                ("Código", "center", "white"),
                ("Asignatura", "left", "bold white"),
                ("Cr.", "center", "yellow"),
            ],
        )
        for c in activos:
            tabla.add_row(c["id_matricula"], c["codigo_curso"], c["nombre_curso"], str(c["creditos"]))
        console.print(tabla)

        id_mat = Prompt.ask(
            "\n[bold cyan]Ingrese ID de matrícula a retirar (Enter para cancelar)[/bold cyan]",
            default="",
        ).strip().upper()
        if not id_mat:
            return

        ids_propios = {c["id_matricula"] for c in activos}
        if id_mat not in ids_propios:
            mostrar_error("Solo puede retirar asignaturas pertenecientes a su propia matrícula activa.")
            pausar()
            return

        try:
            if Confirm.ask(f"¿Confirma el retiro oficial de la matrícula [bold yellow]{id_mat}[/bold yellow]?"):
                self.sistema.retirar_curso(id_mat)
                mostrar_exito(f"Retiro registrado correctamente para la matrícula {id_mat}.")
        except ValueError as err:
            mostrar_error(str(err))
        pausar()

    def _vista_plan_estudios(self) -> None:
        assert self.estudiante_actual is not None
        est = self.estudiante_actual
        limpiar_pantalla()
        mostrar_titulo_seccion("PLAN DE ESTUDIOS UTP", f"Facultad del estudiante: {est.facultad}")

        tabla = crear_tabla_estandar(
            f"Catálogo de Asignaturas ({len(self.sistema.cursos)} Cursos)",
            [
                ("Código", "center", "bold cyan"),
                ("Asignatura", "left", "bold white"),
                ("Cr.", "center", "yellow"),
                ("Ciclo", "center", "white"),
                ("Facultad", "left", "bright_white"),
                ("Docente", "left", "green"),
                ("Prereq.", "center", "dim"),
            ],
        )
        for c in self.sistema.cursos:
            tabla.add_row(
                c.codigo,
                c.nombre,
                str(c.creditos),
                c.ciclo_romano,
                c.facultad,
                c.docente,
                c.prerequisito or "-",
            )
        console.print(tabla)
        pausar()

    def _vista_cadena_prerequisitos(self) -> None:
        limpiar_pantalla()
        mostrar_titulo_seccion(
            "RUTA DE PREREQUISITOS DE LA MALLA UTP",
            "Consulta la secuencia completa de asignaturas previas exigidas para un curso",
        )
        cod = Prompt.ask("[bold cyan]Ingrese código del curso (ej. IS401, II401, CF301)[/bold cyan]").strip()
        if not cod:
            return
        try:
            curso = self.sistema.obtener_curso(cod)
            assert curso is not None
            cadena = self.sistema.obtener_cadena_prerequisitos(cod)
            if not cadena:
                mostrar_exito(
                    f"La asignatura [bold cyan]{curso.codigo} - {curso.nombre}[/bold cyan] "
                    "no tiene prerequisitos previos. Puedes matricularla directamente."
                )
            else:
                tabla = crear_tabla_estandar(
                    f"Cadena de Prerequisitos para {curso.codigo} — {curso.nombre}",
                    [
                        ("Orden", "center", "bold yellow"),
                        ("Código", "center", "bold cyan"),
                        ("Asignatura Requerida", "left", "white"),
                        ("Ciclo", "center", "white"),
                        ("Créditos", "center", "yellow"),
                    ],
                )
                for idx, req in enumerate(cadena, start=1):
                    tabla.add_row(str(idx), req.codigo, req.nombre, req.ciclo_romano, str(req.creditos))
                console.print(tabla)
                ruta_txt = " → ".join(c.codigo for c in cadena) + f" → [bold green]{curso.codigo}[/bold green]"
                mostrar_info("Secuencia Curricular Sugerida", ruta_txt)
        except ValueError as err:
            mostrar_error(str(err))
        pausar()

    # ==================== 2. MIS NOTAS Y EVALUACIONES ====================
    def _submenu_notas(self) -> None:
        assert self.estudiante_actual is not None
        est = self.estudiante_actual

        while True:
            limpiar_pantalla()
            mostrar_titulo_seccion(
                "MIS NOTAS Y EVALUACIONES",
                f"{est.nombre_completo} ({est.codigo}) • Nota mínima aprobatoria UTP: {NOTA_MINIMA_APROBATORIA}",
            )
            renderizar_menu_panel(
                "CONSULTA Y GESTIÓN DE CALIFICACIONES",
                [
                    ("1", "Ver mi Boleta de Notas Oficial", "Detalle de EC (40%), EP (30%), EF (30%), Sustitutorio y Nota Final"),
                    ("2", "Registrar / Actualizar Calificaciones", "Ingresar o modificar notas parciales de mis cursos matriculados"),
                    ("3", "Registrar Examen Sustitutorio", "Reemplaza la menor nota entre EP y EF (promedio previo >= 7.0)"),
                    ("4", "Simulador de Nota Final UTP", "Calcula cuánto necesitas en el Examen Final para aprobar con 12"),
                    ("0", "Volver al Menú Principal", "Regresar al menú del estudiante"),
                ],
            )
            op = Prompt.ask("\n[bold bright_yellow]➤ Opción[/bold bright_yellow]", choices=["0", "1", "2", "3", "4"], default="1")
            if op == "0":
                break
            if op == "1":
                self._vista_boleta_oficial()
            elif op == "2":
                self._actualizar_notas_propias_ui(solo_sustitutorio=False)
            elif op == "3":
                self._actualizar_notas_propias_ui(solo_sustitutorio=True)
            elif op == "4":
                self._simulador_nota_final_ui()

    def _vista_boleta_oficial(self) -> None:
        assert self.estudiante_actual is not None
        est = self.estudiante_actual
        boleta = self.sistema.obtener_boleta_estudiante(est.codigo, periodo=PERIODO_ACTUAL)

        limpiar_pantalla()
        mostrar_titulo_seccion("BOLETA DE NOTAS OFICIAL UTP", f"{est.nombre_completo} ({est.codigo}) • {PERIODO_DESCRIPCION}")
        if not boleta["cursos"]:
            mostrar_advertencia("No registra cursos matriculados en el periodo actual.")
            pausar()
            return

        tabla = crear_tabla_estandar(
            "Detalle de Evaluaciones (EC 40% • EP 30% • EF 30% • Redondeo 0.5 a favor)",
            [
                ("ID Mat.", "center", "dim"),
                ("Código", "center", "bold cyan"),
                ("Asignatura", "left", "white"),
                ("Cr.", "center", "yellow"),
                ("EC", "right", "white"),
                ("EP", "right", "white"),
                ("EF", "right", "white"),
                ("Sust.", "right", "magenta"),
                ("Prom.", "right", "white"),
                ("Final", "center", "bold"),
                ("Condición", "center", "white"),
            ],
        )
        for c in boleta["cursos"]:
            tabla.add_row(
                c["id_matricula"],
                c["codigo_curso"],
                c["nombre_curso"],
                str(c["creditos"]),
                formatear_nota(c["ec"]),
                formatear_nota(c["ep"]),
                formatear_nota(c["ef"]),
                formatear_nota(c["sustitutorio"]),
                formatear_nota(c["promedio_decimal"]),
                formatear_nota(c["nota_final"], entero=True),
                formatear_condicion(c["condicion"]),
            )
        console.print(tabla)

        prom = boleta["promedio_ponderado"]
        mostrar_info(
            "Resumen del Periodo Académico",
            f"• Créditos matriculados: [bold cyan]{boleta['total_creditos']}[/bold cyan]\n"
            f"• Promedio ponderado semestral: {formatear_nota(prom)}\n"
            f"• Nivel de desempeño: [bold yellow]{boleta['rendimiento']}[/bold yellow]",
        )
        pausar()

    def _actualizar_notas_propias_ui(self, solo_sustitutorio: bool = False) -> None:
        assert self.estudiante_actual is not None
        est = self.estudiante_actual
        boleta = self.sistema.obtener_boleta_estudiante(est.codigo, periodo=PERIODO_ACTUAL)
        activos = [c for c in boleta["cursos"] if c["estado_matricula"] == "Matriculado"]

        limpiar_pantalla()
        titulo = "REGISTRO DE EXAMEN SUSTITUTORIO" if solo_sustitutorio else "REGISTRO DE CALIFICACIONES"
        mostrar_titulo_seccion(titulo, f"{est.nombre_completo} ({est.codigo})")

        if not activos:
            mostrar_advertencia("No tiene cursos activos para registrar calificaciones.")
            pausar()
            return

        tabla = crear_tabla_estandar(
            "Mis Cursos Activos",
            [
                ("ID Matrícula", "center", "bold cyan"),
                ("Asignatura", "left", "white"),
                ("EC", "right", "white"),
                ("EP", "right", "white"),
                ("EF", "right", "white"),
                ("Sust.", "right", "magenta"),
                ("Final", "center", "bold"),
                ("Condición", "center", "white"),
            ],
        )
        for c in activos:
            tabla.add_row(
                c["id_matricula"],
                f"{c['codigo_curso']} - {c['nombre_curso']}",
                formatear_nota(c["ec"]),
                formatear_nota(c["ep"]),
                formatear_nota(c["ef"]),
                formatear_nota(c["sustitutorio"]),
                formatear_nota(c["nota_final"], entero=True),
                formatear_condicion(c["condicion"]),
            )
        console.print(tabla)

        id_mat = Prompt.ask(
            "\n[bold cyan]Ingrese ID de matrícula (Enter para cancelar)[/bold cyan]",
            default="",
        ).strip().upper()
        if not id_mat:
            return

        curso_sel = next((c for c in activos if c["id_matricula"] == id_mat), None)
        if curso_sel is None:
            mostrar_error("El ID de matrícula no corresponde a uno de sus cursos activos.")
            pausar()
            return

        try:
            if solo_sustitutorio:
                sust = self._pedir_nota_opcional("Nota Examen Sustitutorio", actual=curso_sel["sustitutorio"])
                if sust is None:
                    mostrar_advertencia("No se ingresó calificación.")
                    pausar()
                    return
                actualizada = self.sistema.registrar_notas(id_mat, sustitutorio=sust)
            else:
                ec = self._pedir_nota_opcional("Evaluación Continua (EC - 40%)", actual=curso_sel["ec"])
                ep = self._pedir_nota_opcional("Examen Parcial (EP - 30%)", actual=curso_sel["ep"])
                ef = self._pedir_nota_opcional("Examen Final (EF - 30%)", actual=curso_sel["ef"])
                actualizada = self.sistema.registrar_notas(id_mat, ec=ec, ep=ep, ef=ef)

            prom = calcular_promedio_vigesimal(actualizada.evaluacion)
            nota_ent = redondear_nota_peru(prom) if prom is not None else None
            mostrar_exito(
                f"Calificación actualizada en {actualizada.id_matricula}.\n"
                f"  • Promedio decimal: {formatear_nota(prom)}  |  Nota Final UTP: {formatear_nota(nota_ent, entero=True)}"
            )
        except ValueError as err:
            mostrar_error(str(err))
        pausar()

    def _simulador_nota_final_ui(self) -> None:
        limpiar_pantalla()
        mostrar_titulo_seccion(
            "SIMULADOR DE NOTA FINAL UTP",
            "Calcula la calificación mínima en el Examen Final (30%) considerando redondeo 0.5 a favor",
        )
        ec = self._pedir_nota_obligatoria("Nota de Evaluación Continua (EC - 40%)")
        ep = self._pedir_nota_obligatoria("Nota de Examen Parcial (EP - 30%)")

        tabla = crear_tabla_estandar(
            "Escenarios de Calificación Requerida en el Examen Final (EF)",
            [
                ("Meta Nota Final UTP", "center", "bold cyan"),
                ("Promedio Decimal Mínimo", "center", "white"),
                ("Nota Necesaria en EF", "right", "bold"),
                ("Viabilidad", "left", "white"),
            ],
        )
        for meta, etiqueta in [
            (12, "12 (Aprobación mínima UTP)"),
            (14, "14 (Nivel Bueno)"),
            (16, "16 (Nivel Sobresaliente)"),
            (18, "18 (Nivel Excelente)"),
        ]:
            req = calcular_nota_necesaria_ef(ec=ec, ep=ep, nota_objetivo=meta)
            if req <= 0:
                viabilidad = "[bold green]Ya asegurado[/bold green]"
                req_fmt = "[bold green]00.00[/bold green]"
            elif req <= 20.0:
                viabilidad = "[green]Alcanzable en Examen Final[/green]"
                req_fmt = formatear_nota(req)
            else:
                viabilidad = "[bold red]Requiere Examen Sustitutorio[/bold red]"
                req_fmt = f"[bold red]{req:.2f} (> 20)[/bold red]"
            tabla.add_row(etiqueta, f"{meta - 0.5:.2f}", req_fmt, viabilidad)

        console.print()
        console.print(tabla)
        pausar()

    # ==================== 3. RENDIMIENTO Y ESTADÍSTICAS ====================
    def _submenu_rendimiento(self) -> None:
        assert self.estudiante_actual is not None
        est = self.estudiante_actual

        while True:
            limpiar_pantalla()
            mostrar_titulo_seccion(
                "MI RENDIMIENTO Y ESTADÍSTICAS ACADÉMICAS",
                f"{est.nombre_completo} • {est.carrera} • Campus {est.sede}",
            )
            renderizar_menu_panel(
                "REPORTES DE DESEMPEÑO",
                [
                    ("1", "Mi Desempeño vs. Carrera y Campus UTP", "Comparativo personal, percentiles y distribución de calificaciones"),
                    ("2", "Cuadro de Mérito (Mi Carrera y UTP)", "Posición en Décimo, Quinto, Tercio y Medio Superior"),
                    ("3", "Dificultad de Asignaturas y Evaluaciones", "Cursos con mayor exigencia y relación entre EC, EP y EF"),
                    ("4", "Diagnóstico Preventivo y Alerta SAE", "Identificación de riesgo académico y seguimiento sugerido"),
                    ("5", "Exportar Reportes Académicos (CSV)", "Guardar resumen consolidado y cuadro de mérito en reportes/"),
                    ("0", "Volver al Menú Principal", "Regresar al menú del estudiante"),
                ],
            )
            op = Prompt.ask(
                "\n[bold bright_yellow]➤ Opción[/bold bright_yellow]",
                choices=["0", "1", "2", "3", "4", "5"],
                default="1",
            )
            if op == "0":
                break

            analizador = self._obtener_analizador()
            if op == "1":
                self._vista_desempeno_comparativo(analizador)
            elif op == "2":
                self._vista_cuadro_merito(analizador)
            elif op == "3":
                self._vista_cursos_y_correlacion(analizador)
            elif op == "4":
                self._vista_alerta_sae(analizador)
            elif op == "5":
                rutas = analizador.exportar_reportes_csv()
                lista_txt = "\n".join(f"  • {r}" for r in rutas)
                mostrar_exito(f"Se exportaron {len(rutas)} reportes académicos correctamente:\n{lista_txt}")
                pausar()

    def _vista_desempeno_comparativo(self, analizador: AnalizadorAcademico) -> None:
        assert self.estudiante_actual is not None
        est = self.estudiante_actual
        comp = analizador.resumen_comparativo_estudiante(est.codigo)
        glob = analizador.resumen_global()

        limpiar_pantalla()
        mostrar_titulo_seccion("MI DESEMPEÑO COMPARATIVO UTP", f"{est.carrera} • Campus {est.sede}")

        pares = [
            ("Mi Promedio Ponderado", f"{comp['promedio_estudiante']:.2f} / 20" if comp["tiene_notas"] else "Sin notas"),
            (f"Promedio de mi Carrera ({est.carrera})", f"{comp['promedio_carrera']:.2f} / 20"),
            (f"Promedio de mi Campus ({est.sede})", f"{comp['promedio_campus']:.2f} / 20"),
            ("Promedio General UTP", f"{glob['media']:.2f} / 20 (Mediana: {glob['mediana']:.2f})"),
            ("Mi Puesto en la Carrera / UTP", f"#{comp['puesto_carrera']}/{comp['total_carrera']}  |  #{comp['puesto_utp']}/{comp['total_utp']}" if comp["tiene_notas"] else "--"),
            ("Percentil Académico Personal", f"Superior al {comp['percentil_estudiante']:.1f}% de estudiantes" if comp["tiene_notas"] else "--"),
            ("Clasificación de Mérito", comp["merito"]),
            ("Dispersión UTP (Desv. Est. / IQR)", f"{glob['desv_estandar']:.2f} / {glob['iqr']:.2f}"),
            ("Tasa Global de Aprobación UTP", f"{glob['tasa_aprobacion']:.1f}% ({glob['total_aprobados']} aprobadas)"),
        ]
        imprimir_fila_kv(pares, "Indicadores de Rendimiento Académico")

        hist = analizador.distribucion_notas_histograma()
        max_cant = max((h["cantidad"] for h in hist), default=1)
        tabla_hist = crear_tabla_estandar(
            "Distribución de Notas en la Escala Vigesimal UTP",
            [
                ("Rango Vigesimal", "left", "white"),
                ("Frecuencia Gráfica", "left", "white"),
                ("Actas", "right", "bold cyan"),
                ("%", "right", "yellow"),
            ],
        )
        colores = ["red", "bright_red", "yellow", "cyan", "green", "bold green"]
        for item, color in zip(hist, colores):
            tabla_hist.add_row(
                item["rango"],
                barra_horizontal(item["cantidad"], max_cant, ancho=26, color=color),
                str(item["cantidad"]),
                f"{item['porcentaje']:.1f}%",
            )
        console.print()
        console.print(tabla_hist)
        pausar()

    def _vista_cuadro_merito(self, analizador: AnalizadorAcademico) -> None:
        assert self.estudiante_actual is not None
        est = self.estudiante_actual

        alcance = self._elegir_de_lista(
            "Seleccione el alcance del Cuadro de Mérito",
            [
                f"Mi Carrera ({est.carrera})",
                "General UTP (Todas las carreras y campus)",
            ],
        )
        df_merito = analizador.orden_merito_estudiantes()
        if alcance.startswith("Mi Carrera"):
            df_mostrar = df_merito[df_merito["carrera"] == est.carrera].copy().reset_index(drop=True)
            df_mostrar["puesto"] = range(1, len(df_mostrar) + 1)
            titulo_tabla = f"Cuadro de Mérito — {est.carrera}"
        else:
            df_mostrar = df_merito
            titulo_tabla = f"Cuadro de Mérito General UTP ({len(df_mostrar)} Estudiantes)"

        limpiar_pantalla()
        mostrar_titulo_seccion("ORDEN DE MÉRITO ACADÉMICO UTP", "Promedio ponderado por créditos")
        tabla = crear_tabla_estandar(
            titulo_tabla,
            [
                ("#", "center", "bold yellow"),
                ("Código UTP", "center", "cyan"),
                ("Estudiante", "left", "white"),
                ("Carrera", "left", "dim"),
                ("Campus", "center", "magenta"),
                ("Cr.", "center", "white"),
                ("Ponderado", "right", "bold"),
                ("Mérito", "left", "white"),
            ],
        )
        for row in df_mostrar.itertuples(index=False):
            es_actual = str(row.codigo_estudiante) == est.codigo
            nombre_fmt = f"[bold bright_yellow]▶ {row.nombre_completo} (Tú)[/bold bright_yellow]" if es_actual else str(row.nombre_completo)
            tabla.add_row(
                str(row.puesto),
                str(row.codigo_estudiante),
                nombre_fmt,
                str(row.carrera),
                str(row.sede),
                str(row.creditos),
                formatear_nota(float(row.promedio_ponderado)),
                formatear_merito(str(row.merito)),
            )
        console.print(tabla)
        pausar()

    def _vista_cursos_y_correlacion(self, analizador: AnalizadorAcademico) -> None:
        limpiar_pantalla()
        mostrar_titulo_seccion(
            "ANÁLISIS DE EXIGENCIA POR ASIGNATURA Y EVALUACIONES",
            "Identificación de asignaturas con mayor índice de desaprobación y relación entre componentes",
        )
        df_cur = analizador.analisis_por_curso().head(12)
        tabla = crear_tabla_estandar(
            "Asignaturas Ordenadas por Exigencia Académica (Menor a Mayor Aprobación)",
            [
                ("Código", "center", "bold cyan"),
                ("Asignatura", "left", "white"),
                ("Cr.", "center", "yellow"),
                ("Prom.", "right", "bold"),
                ("Min — Max", "center", "dim"),
                ("Tasa Aprobación", "left", "white"),
            ],
        )
        for r in df_cur.itertuples(index=False):
            tasa = float(r.tasa_aprobacion)
            color = "green" if tasa >= 80 else ("yellow" if tasa >= 65 else "red")
            tabla.add_row(
                str(r.codigo_curso),
                str(r.nombre_curso),
                str(r.creditos),
                formatear_nota(float(r.promedio)),
                f"{float(r.minima):.1f} — {float(r.maxima):.1f}",
                f"{barra_horizontal(tasa, 100.0, ancho=14, color=color)} [{color}]{tasa:.1f}%[/{color}]",
            )
        console.print(tabla)
        console.print()

        corr = analizador.matriz_correlacion_evaluaciones()
        etiquetas = {
            "ec": "Eval. Continua (EC)",
            "ep": "Examen Parcial (EP)",
            "ef": "Examen Final (EF)",
            "nota_decimal": "Nota Final",
        }
        t_corr = crear_tabla_estandar(
            "Relación Estadística entre Componentes de Evaluación (Índice de Correlación)",
            [("Componente", "left", "bold cyan")] + [(etiquetas[c], "right", "white") for c in corr.columns],
        )
        for idx in corr.index:
            vals = []
            for col in corr.columns:
                val = float(corr.loc[idx, col])
                estilo = "bold green" if val >= 0.75 else ("yellow" if val >= 0.45 else "dim")
                vals.append(f"[{estilo}]{val:.3f}[/{estilo}]")
            t_corr.add_row(etiquetas[idx], *vals)
        console.print(t_corr)
        pausar()

    def _vista_alerta_sae(self, analizador: AnalizadorAcademico) -> None:
        assert self.estudiante_actual is not None
        est = self.estudiante_actual
        comp = analizador.resumen_comparativo_estudiante(est.codigo)
        boleta = self.sistema.obtener_boleta_estudiante(est.codigo, periodo=PERIODO_ACTUAL)
        eval_logica = self.sistema.evaluar_reglas_estudiante(est.codigo, periodo=PERIODO_ACTUAL)

        limpiar_pantalla()
        mostrar_titulo_seccion(
            "DIAGNÓSTICO PREVENTIVO Y DICTÁMENES REGLAMENTARIOS UTP (SAE)",
            f"Evaluación integral de situación académica para {est.nombre_completo}",
        )

        # Tabla formal de dictámenes deducidos por las reglas reglamentarias UTP
        if eval_logica["dictamenes"]:
            t_dict = crear_tabla_estandar(
                "Dictámenes Académicos Vigentes (Reglamento de Pregrado UTP)",
                [
                    ("Dictamen / Beneficio", "left", "bold cyan"),
                    ("Sustento Reglamentario", "left", "white"),
                ],
            )
            for d in eval_logica["dictamenes"]:
                estilo_tit = (
                    f"[bold red]▲ {d['titulo']}[/bold red]"
                    if d["predicado"] in {"requiere_tutoria_sae", "carga_minima"}
                    else f"[bold green]✔ {d['titulo']}[/bold green]"
                )
                t_dict.add_row(estilo_tit, d["justificacion"])
            console.print(t_dict)
            console.print()

        if eval_logica["sustitutorios"]:
            t_sust = crear_tabla_estandar(
                "Cursos con Derecho a Examen Sustitutorio",
                [
                    ("Código", "center", "bold yellow"),
                    ("Asignatura", "left", "white"),
                    ("Motivo", "left", "dim"),
                ],
            )
            for s in eval_logica["sustitutorios"]:
                t_sust.add_row(s["codigo_curso"], s["nombre_curso"], s["justificacion"])
            console.print(t_sust)
            console.print()

        cursos_riesgo = [c for c in boleta["cursos"] if c["condicion"] == "Desaprobado"]
        if not comp["en_riesgo"] and not cursos_riesgo:
            mostrar_exito(
                "Tu situación académica es ÓPTIMA.\n"
                f"  • Promedio ponderado actual: {comp['promedio_estudiante']:.2f} / 20\n"
                f"  • Posición académica: {comp['merito']} (#{comp['puesto_carrera']} en tu carrera).\n"
                "  • No presentas asignaturas desaprobadas ni alertas preventivas."
            )
        else:
            mostrar_advertencia(
                "Se han detectado indicadores que requieren seguimiento académico:\n"
                f"  • Promedio ponderado: {comp['promedio_estudiante'] or '--'} (mínimo aprobatorio UTP: {NOTA_MINIMA_APROBATORIA})\n"
                f"  • Cursos desaprobados en el ciclo: {len(cursos_riesgo)}\n"
                "  • Recomendación SAE: Solicitar tutoría académica, usar el Simulador de Nota Final y evaluar Examen Sustitutorio."
            )
            if cursos_riesgo:
                tabla = crear_tabla_estandar(
                    "Asignaturas con Alerta Académica (< 12)",
                    [
                        ("Código", "center", "bold red"),
                        ("Asignatura", "left", "white"),
                        ("EC", "right", "white"),
                        ("EP", "right", "white"),
                        ("EF", "right", "white"),
                        ("Final", "center", "bold red"),
                    ],
                )
                for c in cursos_riesgo:
                    tabla.add_row(
                        c["codigo_curso"],
                        c["nombre_curso"],
                        formatear_nota(c["ec"]),
                        formatear_nota(c["ep"]),
                        formatear_nota(c["ef"]),
                        formatear_nota(c["nota_final"], entero=True),
                    )
                console.print(tabla)

        console.print()
        df_campus = analizador.analisis_por_sede()
        t_camp = crear_tabla_estandar(
            "Referencia Nacional por Campus UTP",
            [
                ("Campus UTP", "left", "bold magenta"),
                ("Estudiantes", "center", "cyan"),
                ("Promedio", "right", "bold"),
                ("Tasa Aprobación", "left", "white"),
            ],
        )
        for r in df_campus.itertuples(index=False):
            barra = barra_horizontal(float(r.tasa_aprobacion), 100.0, ancho=14, color="cyan")
            t_camp.add_row(
                str(r.sede),
                str(r.estudiantes),
                formatear_nota(float(r.promedio)),
                f"{barra} [cyan]{float(r.tasa_aprobacion):.1f}%[/cyan]",
            )
        console.print(t_camp)
        pausar()

    # ==================== 4. ESTADO DE CUENTA Y PENSIONES ====================
    def _vista_estado_cuenta(self) -> None:
        assert self.estudiante_actual is not None
        est = self.estudiante_actual
        boleta = self.sistema.obtener_boleta_estudiante(est.codigo, periodo=PERIODO_ACTUAL)
        creditos = boleta["total_creditos"]

        limpiar_pantalla()
        mostrar_titulo_seccion(
            "ESTADO DE CUENTA Y PENSIONES UTP",
            f"{est.nombre_completo} ({est.codigo}) • {PERIODO_DESCRIPCION}",
        )

        tabla = crear_tabla_estandar(
            f"Simulación de Pensiones para {creditos} Créditos Matriculados (Tarifa base: {MONEDA} {COSTO_POR_CREDITO_SOLES:.2f}/cr.)",
            [
                ("Escala Institucional", "left", "bold white"),
                ("Inversión Semestral Total", "right", "bold green"),
                ("Cuota Mensual Referencial (5 cuotas)", "right", "bold cyan"),
            ],
        )
        for escala, total in boleta["pension_escalas"].items():
            cuota = total / 5.0
            tabla.add_row(escala, f"{MONEDA} {total:,.2f}", f"{MONEDA} {cuota:,.2f}")
        console.print(tabla)

        mostrar_info(
            "Información de Pagos",
            "• El cálculo se actualiza automáticamente al agregar o retirar asignaturas de tu matrícula.\n"
            "• Las cuotas mensuales corresponden al fraccionamiento regular de 5 armadas por ciclo académico.",
        )
        pausar()

    # ==================== 5. VALIDACIÓN DE ACTAS ACADÉMICAS ====================
    def _vista_validacion_actas(self) -> None:
        limpiar_pantalla()
        mostrar_titulo_seccion(
            "VALIDACIÓN Y CONSOLIDACIÓN DE ACTAS ACADÉMICAS",
            "Verificación automática de integridad, duplicados, rango vigesimal (0-20) e inasistencias NSP",
        )
        origen = self._elegir_de_lista(
            "Seleccione el lote de actas académicas a verificar",
            [
                "Actas preliminares de cierre de ciclo (detección y corrección de incidencias)",
                "Actas consolidadas actuales del portal",
            ],
        )
        usar_externas = origen.startswith("Actas preliminares")

        criterio = self._elegir_de_lista(
            "Tratamiento de evaluaciones sin nota / NSP",
            [
                "mediana_curso — Estimar según mediana histórica de la asignatura",
                "cero — Aplicar 0.0 (Reglamento NSP — No Se Presentó)",
                "eliminar — Excluir actas incompletas del consolidado",
            ],
        )
        estrategia = criterio.split(" ")[0]

        analizador = self._obtener_analizador(usar_actas_externas=usar_externas, estrategia_nulos=estrategia)
        aud = analizador.auditoria

        limpiar_pantalla()
        mostrar_titulo_seccion("REPORTE DE INTEGRIDAD DE ACTAS ACADÉMICAS")
        pares = [
            ("Registros procesados inicialmente", aud["filas_iniciales"]),
            ("Duplicados exactos depurados", aud["duplicados_exactos_eliminados"]),
            ("Duplicados por matrícula (Alumno + Curso + Periodo)", aud["duplicados_clave_eliminados"]),
            ("Códigos y estados estandarizados", aud["textos_normalizados"]),
            ("Calificaciones fuera del rango [0 - 20] corregidas", aud["outliers_vigesimales_corregidos"]),
            ("Incidencias de rango detectadas", ", ".join(aud["detalle_outliers"]) or "Ninguna"),
            ("Evaluaciones faltantes / NSP tratadas", aud["nulos_evaluacion_tratados"]),
            ("Criterio aplicado a faltantes", aud["estrategia_nulos"]),
            ("Actas consolidadas válidas", aud["filas_finales"]),
        ]
        imprimir_fila_kv(pares, "Auditoría de Calidad de Registros")

        if Confirm.ask("\n¿Desea exportar el consolidado de actas verificadas a CSV?", default=False):
            rutas = analizador.exportar_reportes_csv()
            mostrar_exito(f"Consolidado exportado correctamente en: {rutas[0]}")
        pausar()

    # ==================== 6. MI PERFIL Y CORRECCIÓN DE DATOS ====================
    def _vista_editar_perfil(self) -> None:
        assert self.estudiante_actual is not None
        est = self.estudiante_actual

        while True:
            limpiar_pantalla()
            mostrar_titulo_seccion(
                "MI PERFIL Y DATOS PERSONALES UTP",
                "Consulta o corrige tus datos personales y académicos registrados",
            )
            pares = [
                ("Código UTP", est.codigo),
                ("Correo Institucional", est.correo),
                ("DNI", est.dni),
                ("Nombres", est.nombres),
                ("Apellidos", est.apellidos),
                ("Carrera Profesional", est.carrera),
                ("Facultad", est.facultad),
                ("Ciclo Actual", f"Ciclo {est.ciclo_romano} ({est.ciclo})"),
                ("Campus UTP", est.sede),
            ]
            imprimir_fila_kv(pares, "Ficha del Estudiante")
            console.print()
            renderizar_menu_panel(
                "¿QUÉ DATO DESEA CORREGIR?",
                [
                    ("1", "Corregir Nombres", f"Actual: {est.nombres}"),
                    ("2", "Corregir Apellidos", f"Actual: {est.apellidos}"),
                    ("3", "Corregir DNI", f"Actual: {est.dni}"),
                    ("4", "Cambiar Carrera Profesional", f"Actual: {est.carrera}"),
                    ("5", "Cambiar Ciclo Académico", f"Actual: Ciclo {est.ciclo_romano}"),
                    ("6", "Cambiar Campus UTP", f"Actual: {est.sede}"),
                    ("0", "Volver al Menú Principal", "Regresar al portal del estudiante"),
                ],
            )
            op = Prompt.ask(
                "\n[bold bright_yellow]➤ Opción[/bold bright_yellow]",
                choices=["0", "1", "2", "3", "4", "5", "6"],
                default="0",
            )
            if op == "0":
                break

            try:
                if op == "1":
                    nuevo = self._pedir_texto("Nuevos nombres", defecto=est.nombres)
                    est = self.sistema.actualizar_estudiante(est.codigo, nombres=nuevo)
                elif op == "2":
                    nuevo = self._pedir_texto("Nuevos apellidos", defecto=est.apellidos)
                    est = self.sistema.actualizar_estudiante(est.codigo, apellidos=nuevo)
                elif op == "3":
                    nuevo = self._pedir_dni("Nuevo DNI (8 dígitos)", defecto=est.dni)
                    est = self.sistema.actualizar_estudiante(est.codigo, dni=nuevo)
                elif op == "4":
                    nueva_carrera = self._elegir_de_lista("Seleccione nueva carrera UTP", list(CARRERA_A_FACULTAD.keys()))
                    est = self.sistema.actualizar_estudiante(est.codigo, carrera=nueva_carrera)
                elif op == "5":
                    nuevo_ciclo = self._pedir_entero("Nuevo ciclo (1 a 10)", 1, 10, defecto=est.ciclo)
                    est = self.sistema.actualizar_estudiante(est.codigo, ciclo=nuevo_ciclo)
                elif op == "6":
                    nueva_sede = self._elegir_de_lista("Seleccione nuevo campus UTP", list(SEDES_PERU))
                    est = self.sistema.actualizar_estudiante(est.codigo, sede=nueva_sede)

                self.estudiante_actual = est
                mostrar_exito("Datos actualizados y guardados correctamente.")
            except ValueError as err:
                mostrar_error(str(err))
            pausar()
