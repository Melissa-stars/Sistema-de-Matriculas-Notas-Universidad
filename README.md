# Sistema de Matrículas y Notas — Universidad Tecnológica del Perú (UTP)

Sistema de consola en **Python** diseñado como un **Portal del Estudiante (`UTP+`)** para la gestión de matrículas, registro de calificaciones, edición de perfil y análisis estadístico académico, adaptado al **Reglamento de Estudios de Pregrado de la Universidad Tecnológica del Perú (UTP)**:

- **Escala vigesimal entera (0–20)** con **nota mínima aprobatoria 12** (redondeo de medio punto `0.5` a favor del estudiante: `11.5 → 12`).
- **Códigos de estudiante UTP** (`U24201001`, `U25201025`, etc.) y correo institucional `@utp.edu.pe`.
- **Validación de DNI peruano (8 dígitos)** y carga académica de ciclo regular (mínimo **12 créditos** para alumno regular, tope de **24 créditos**).
- **Facultades, carreras y campus oficiales UTP** a nivel nacional: Lima Centro, Lima Norte, Lima Sur, Lima Este - SJL, Lima Este - Ate, Arequipa, Chiclayo, Trujillo, Piura, Huancayo, Ica y Chimbote.
- **Examen Sustitutorio**, **Simulador de Nota Final**, **Orden de Mérito** (Décimo, Quinto, Tercio y Medio Superior) y **Diagnóstico Preventivo SAE**.

---

## Funcionalidades del Portal del Estudiante

1. **Acceso al Portal:** inicio de sesión con Código UTP o DNI, directorio paginado de los estudiantes registrados y registro de nuevo estudiante.
2. **Mi Matrícula Académica:** constancia de cursos matriculados, inscripción en cursos del catálogo UTP (máx. 24 créditos), registro de cursos nuevos no listados, retiros y consulta del plan de estudios.
3. **Mis Notas y Evaluaciones:** boleta de notas oficial (`EC 40%`, `EP 30%`, `EF 30%`, Sustitutorio y Nota Final UTP), registro/actualización de notas, examen sustitutorio y **Simulador de Nota Final UTP**.
4. **Mi Rendimiento y Orden de Mérito:** comparativo personal frente a tu carrera, campus y promedio UTP, histograma vigesimal, Cuadro de Mérito, dificultad por asignatura, correlación de evaluaciones, diagnóstico SAE y exportación a CSV.
5. **Estado de Cuenta y Pensiones (`S/`):** cálculo automático de inversión semestral y 5 cuotas mensuales según los créditos matriculados.
6. **Validación de Actas Académicas:** auditoría y depuración de duplicados, notas fuera de rango `[0–20]`, textos mal formateados e inasistencias `NSP`.
7. **Mi Perfil y Datos Personales:** consulta y corrección de nombres, apellidos, DNI, carrera, ciclo o campus UTP.

---

## Arquitectura y Enfoque Técnico

- **Multiparadigma (POO + Programación Funcional + Programación Lógica):**
  - **POO:** clase abstracta `Persona(ABC)`, herencia `Estudiante(Persona)` con encapsulación y validación de DNI, fachada `SistemaAcademico` y persistencia `RepositorioCSV`.
  - **Funcional:** modelos inmutables (`@dataclass(frozen=True)` en `Curso`, `Evaluacion` y `Matricula`), funciones puras, closures (`crear_calculador_ponderado`), composición/tuberías (`componer`, `tuberia`), `map`, `filter`, `functools.reduce` y `functools.partial`.
  - **Lógico:** base de hechos (`Hecho`), consultas declarativas con comodines, reglas reglamentarias UTP (`ReglaLogica`) y motor de inferencia con encadenamiento hacia adelante (*Forward Chaining*) en `sistema_universitario/logica/` para deducir cadenas transitivas de prerequisitos, condición de alumno regular, elegibilidad a Beca de Excelencia, Cuadro de Honor, derecho a sustitutorio y alertas SAE.
- **Análisis y Limpieza de Datos (`pandas` y `numpy`):** pipeline auditado de depuración (`drop_duplicates`, `np.clip`, imputación por mediana de curso, `np.where`, `np.select`, `pd.cut`, `z_score`), estadísticas descriptivas (`np.mean`, `np.median`, `np.std`, `np.percentile`, `np.histogram`), `groupby` y correlaciones (`corr`).

```text
Sistema-de-Matriculas-Notas-Universidad/
├── main.py                              # Punto de entrada del sistema
├── requirements.txt                     # Librerías necesarias (pandas, numpy, rich)
├── GUIA_EQUIPO.md                       # Guía de reglas y colaboración para el equipo
├── data/                                # Base de datos CSV (36+ estudiantes, 23+ cursos, 180+ matrículas)
│   ├── estudiantes.csv
│   ├── cursos.csv
│   ├── matriculas_notas.csv
│   └── matriculas_raw_demo.csv
├── reportes/                            # Reportes CSV exportados desde el portal
├── sistema_universitario/
│   ├── config.py                        # Reglas oficiales UTP y constantes
│   ├── modelos/                         # Persona, Estudiante, Curso, Evaluacion, Matricula
│   ├── funcional/                       # Reglas UTP puras, HOF, closures, pipelines y simulador
│   ├── logica/                          # Base de hechos, reglas declarativas y motor de inferencia
│   ├── servicios/                       # RepositorioCSV y SistemaAcademico
│   ├── analisis/                        # Limpieza y estadísticas con pandas y numpy
│   └── interfaz/                        # Menús y componentes visuales en consola (rich)
└── tests/
    └── test_sistema.py                  # Pruebas unitarias y de integración
```

---

## Guía de Instalación y Ejecución (al descargar del repositorio)

### 1. Requisitos previos
Antes de iniciar, asegúrate de tener instalado en tu computadora:
- **Python 3.10 o superior** (descargar desde https://www.python.org/downloads/).
  - *Importante en Windows:* durante la instalación marca la casilla **"Add python.exe to PATH"**.
- **Git** (opcional, si clonas el repositorio desde terminal; también puedes descargarlo como archivo ZIP desde GitHub).

### 2. ¿Es necesario descargar librerías?
**Sí.** La primera vez que descargues el proyecto debes instalar las **3 librerías externas** listadas en `requirements.txt` para que el sistema funcione:
- `pandas` (gestión, limpieza y análisis de tablas de datos)
- `numpy` (cálculos estadísticos y vectorización)
- `rich` (menús, tablas, colores y gráficos en consola)

Puedes descargar las 3 juntas con el archivo de requisitos **(recomendado)**:
```powershell
pip install -r requirements.txt
```

O instalarlas directamente indicando cada librería por nombre:
```powershell
pip install pandas numpy rich
```

---

### 3. Pasos para instalar e iniciar el sistema

#### En Windows (PowerShell o terminal de VS Code / PyCharm)

```powershell
# 1. Descargar el repositorio y entrar a la carpeta
git clone <URL_DEL_REPOSITORIO>
cd Sistema-de-Matriculas-Notas-Universidad

# 2. Crear un entorno virtual (solo la primera vez)
python -m venv .venv

# 3. Activar el entorno virtual
.\.venv\Scripts\Activate.ps1

# 4. Descargar e instalar las librerías necesarias (solo la primera vez)
pip install -r requirements.txt

# 5. Iniciar el sistema
python main.py
```

> **¿Tuviste algún problema en Windows?**
> - **Si PowerShell bloquea `Activate.ps1`** (error de permisos de ejecución), no necesitas activarlo; usa estos dos comandos directamente:
>   ```powershell
>   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
>   .\.venv\Scripts\python.exe main.py
>   ```
> - **Si `python` no funciona** (error de acceso o Microsoft Store), reemplaza `python` por `py` en el paso 2 (`py -m venv .venv`).

#### En macOS / Linux

```bash
# 1. Descargar el repositorio y entrar a la carpeta
git clone <URL_DEL_REPOSITORIO>
cd Sistema-de-Matriculas-Notas-Universidad

# 2. Crear y activar el entorno virtual (solo la primera vez)
python3 -m venv .venv
source .venv/bin/activate

# 3. Descargar e instalar las librerías necesarias (solo la primera vez)
pip install -r requirements.txt

# 4. Iniciar el sistema
python main.py
```

---

### 4. ¿Qué comando usar las siguientes veces?
Una vez creado `.venv` e instaladas las librerías, **no vuelves a instalar nada**. Para volver a abrir el sistema solo ejecuta desde la carpeta del proyecto:

- **Windows:**
  ```powershell
  .\.venv\Scripts\python.exe main.py
  ```
- **macOS / Linux:**
  ```bash
  ./.venv/bin/python main.py
  ```

### 5. Ejecutar las pruebas automatizadas (opcional)
Para comprobar que toda la instalación, cálculos y análisis funcionan correctamente:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

---

### Nota para trabajo en equipo (Git)
- **Guía para integrantes del equipo:** si vas a agregar funciones, editar módulos o colaborar en el proyecto, lee primero [`GUIA_EQUIPO.md`](GUIA_EQUIPO.md) (explica cómo funciona cada capa, qué no se debe tocar y el checklist antes de hacer `git push`).
- **No subir la carpeta `.venv/`** al repositorio (ya está excluida en `.gitignore`); cada integrante debe crear su propio entorno virtual ejecutando los pasos de arriba.
- Si borran o no descargan los archivos de `data/`, el sistema los regenera automáticamente al ejecutar `main.py`.
- **Códigos UTP de ejemplo para probar al iniciar:** `U24201001` (Quinto Superior) o `U25201028` (alerta SAE / sustitutorio). También puedes consultar todos los códigos desde la opción **2. Directorio de Estudiantes** o registrar uno nuevo en la opción **3**.

## Interfaz visual de consola

El portal usa [Rich](https://github.com/Textualize/rich) para mostrar:

- Logo **UTP+** en letras de bloque con degradado rojo institucional.
- Ilustración de portada dibujada con medios bloques (`▀`) a partir de `assets/portada.png`.
  Para usar tu propia imagen, reemplaza ese archivo por otro PNG (mejor con fondo transparente).
  Requiere `pillow`; si no está instalado, el sistema funciona igual sin la imagen.
- Tarjetas de resumen, barras de progreso (créditos, promedio, cursos aprobados) y un consejo
  del reglamento en la pantalla de acceso.
- Animación de carga al iniciar. Para desactivarla: variable de entorno `UTP_SIN_ANIMACION=1`.

Para una mejor vista usa una terminal moderna con colores reales (Windows Terminal o la terminal
de VS Code) y una ventana de al menos 100 columnas de ancho.
