# Sistema de Matrículas y Notas UTP

Aplicación educativa de consola para explorar un portal estudiantil universitario. Permite gestionar matrículas y notas, consultar el rendimiento académico y revisar información guardada en archivos CSV. Está implementada en Python y usa Rich para presentar menús y tablas en la terminal.

> **Aviso:** es un proyecto demostrativo con datos de ejemplo; no es un sistema oficial de la Universidad Tecnológica del Perú ni debe usarse para trámites reales.

## Funcionalidades

- Acceso por código de estudiante o DNI, directorio paginado y registro de estudiantes.
- Matrícula, consulta y retiro de cursos, con un máximo de 24 créditos por periodo.
- Catálogo de cursos asociado a la carrera. La selección muestra cursos hasta el ciclo actual y omite los que ya están matriculados en el periodo.
- Consulta de plan de estudios y prerequisitos.
- Registro de evaluaciones, cálculo de nota final, sustitutorio y simulador de notas.
- Consultas de rendimiento, orden de mérito, alertas académicas, estado de cuenta y validación de actas.
- Edición de datos personales y académicos.

## Requisitos

- Python 3.10 o superior.
- `pip` para instalar los paquetes de `requirements.txt`.

## Instalación y ejecución

### Windows (PowerShell)

Desde la carpeta del proyecto:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Si no tienes el comando `py`, reemplázalo por `python`. No hace falta activar el entorno virtual si ejecutas Python usando la ruta `.venv\Scripts\python.exe`.

### macOS o Linux

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python main.py
```

La primera ejecución puede inicializar los archivos CSV de demostración en `data/`. Las siguientes veces, ejecuta el comando de inicio correspondiente desde la carpeta del proyecto; no es necesario reinstalar las dependencias.

## Navegación

- Escribe el número mostrado para elegir una opción.
- En los submenús, **0** vuelve al menú anterior. En la pantalla principal, **0** cierra la sesión y sale.
- Después de una consulta o acción, presiona **Enter** para volver a la pantalla anterior.
- En el directorio, las teclas indicadas en pantalla permiten avanzar, retroceder, ingresar o volver.
- En el catálogo de carrera, elige el número del curso y confirma la matrícula. **0** cancela la selección.

Para iniciar sesión con los datos de demostración, puedes consultar la opción **Directorio de Estudiantes**. También puedes probar con `U24201001`.

## Datos y reportes

- `data/estudiantes.csv`: estudiantes de demostración y registrados.
- `data/cursos.csv`: catálogo de asignaturas.
- `data/matriculas_notas.csv`: matrículas y evaluaciones.
- `data/matriculas_raw_demo.csv`: actas de demostración para las opciones de auditoría.
- `reportes/`: ubicación de los CSV exportados por los análisis.

Estos archivos son la persistencia local de la aplicación. Haz una copia de seguridad antes de editarlos manualmente.

## Ejecutar las pruebas

Desde Windows:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Desde macOS o Linux:

```bash
./.venv/bin/python -m unittest discover -s tests -v
```

## Estructura del proyecto

```text
main.py                         Punto de entrada
requirements.txt                Dependencias
sistema_universitario/
  analisis/                      Limpieza y estadísticas académicas
  funcional/                     Cálculos y reglas académicas
  interfaz/                      Menús y componentes visuales de consola
  logica/                        Reglas declarativas y motor de inferencia
  modelos/                       Estudiantes, cursos y matrículas
  servicios/                     Gestión académica y persistencia CSV
  config.py                      Configuración y catálogo por carrera
data/                            Datos de demostración y registros locales
reportes/                         Reportes CSV exportados
tests/                            Pruebas automatizadas
```

Para más información sobre la estructura y las pautas de colaboración, consulta [GUIA_EQUIPO.md](GUIA_EQUIPO.md).
