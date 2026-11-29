# Guía de Colaboración y Desarrollo para el Equipo — Sistema UTP

Este documento explica **cómo funciona internamente el proyecto**, **qué reglas deben respetarse**, **cómo agregar nuevas funciones sin romper nada** y **qué archivos o partes NO se deben tocar sin coordinar con el grupo**.

---

## 1. ¿Cómo funciona el sistema por dentro? (Arquitectura por capas)

El proyecto está dividido en **7 módulos independientes** dentro de `sistema_universitario/`. Cada módulo tiene una única responsabilidad:

```text
main.py (arranque)
  └── interfaz/      → Menús, colores, tablas e inputs del usuario (Rich)
        ├── servicios/     → Reglas de negocio (SistemaAcademico) y guardado en CSV (RepositorioCSV)
        │     ├── modelos/     → Entidades (Persona, Estudiante, Curso, Evaluacion, Matricula)
        │     ├── funcional/   → Funciones puras, cálculos UTP, HOF, pipelines y simulador
        │     └── logica/      → Base de hechos, reglas declarativas y motor de inferencia
        └── analisis/      → Limpieza de actas y estadísticas (pandas + numpy)
```

| Carpeta / Archivo | ¿Qué hace? | ¿Usa `print` / `input`? |
|---|---|---|
| `sistema_universitario/config.py` | Centraliza todas las constantes y reglas UTP (nota aprobatoria `12`, créditos, campus, carreras, pesos). | No |
| `sistema_universitario/modelos/` | Define los datos del sistema: `Persona` y `Estudiante` (POO con herencia y validación de DNI), más `Curso`, `Evaluacion` y `Matricula` (`@dataclass(frozen=True)` inmutables). | No |
| `sistema_universitario/funcional/` | Contiene todas las **funciones puras** de cálculo (`redondear_nota_peru`, `calcular_promedio_vigesimal`, `calcular_nota_necesaria_ef`, `tuberia`, `map`/`filter`/`reduce`, `partial`). | No |
| `sistema_universitario/logica/` | Implementa el **paradigma lógico**: base de hechos (`Hecho`), reglas declarativas UTP (`REGLAS_UTP`) y motor de inferencia (*Forward Chaining*) para prerequisitos transitivos, becas, cuadro de honor, sustitutorio y alertas SAE. | No |
| `sistema_universitario/servicios/` | `SistemaAcademico` coordina matrículas, notas, retiros y búsquedas; `RepositorioCSV` lee y guarda los archivos de `data/`. | No |
| `sistema_universitario/analisis/` | `limpieza.py` depura duplicados, outliers `[0–20]` y nulos con `pandas`/`numpy`; `estadisticas.py` calcula KPIs, histogramas, orden de mérito, correlaciones y alertas SAE. | No |
| `sistema_universitario/interfaz/` | `estilos.py` (banner UTP, tablas, colores) y `menu.py` (todo el flujo interactivo del Portal del Estudiante). | **Sí (único lugar)** |
| `data/` | Base de datos en CSV (`estudiantes.csv`, `cursos.csv`, `matriculas_notas.csv`, `matriculas_raw_demo.csv`). | — |
| `tests/test_sistema.py` | Pruebas automáticas que verifican que nadie haya roto el sistema. | — |

---

## 2. Reglas de negocio UTP que el sistema SIEMPRE debe respetar

Si alguien agrega o modifica funcionalidades, debe mantener intactas estas reglas del **Reglamento de Estudios de Pregrado UTP**:

1. **Escala vigesimal:** todas las notas deben estar estrictamente entre `0.0` y `20.0`.
2. **Nota mínima aprobatoria:** **`12`**.
3. **Redondeo a favor (`0.5`):** `11.5` se redondea a `12` (**Aprobado**) y `11.49` se redondea a `11` (**Desaprobado**). **Nunca** usar el `round()` nativo de Python para notas finales, usar siempre `redondear_nota_peru()`.
4. **Pesos de evaluación:** `EC` (40%), `EP` (30%) y `EF` (30%). Si se crea otra fórmula con `crear_calculador_ponderado()`, la suma de pesos siempre debe ser `1.0`.
5. **Examen Sustitutorio:** solo aplica cuando el curso tiene `EC`, `EP` y `EF` registradas y el promedio previo es `>= 7.0`. Reemplaza automáticamente la menor nota entre `EP` y `EF` únicamente si el sustitutorio la mejora.
6. **Créditos por ciclo regular:** mínimo **`12`** créditos para ser alumno regular y máximo **`24`** créditos permitidos en matrícula.
7. **Identidad peruana y UTP:**
   - **DNI:** exactamente **8 dígitos numéricos** y no puede repetirse entre estudiantes.
   - **Código UTP:** empieza con `U` + año + correlativo (ej. `U26201001`).
   - **Correo institucional:** `<codigo>@utp.edu.pe`.
8. **Enfoque del portal:** toda la interfaz está pensada para el **estudiante UTP** con un lenguaje serio y profesional (evitar textos de prueba o jerga técnica en los menús visibles).

---

## 3. ¿Cómo agregar cosas nuevas al sistema? (Guía práctica)

### Caso A: Agregar una carrera nueva o un campus UTP nuevo
- Solo edita `sistema_universitario/config.py`:
  - Para un campus: agrégalo a la tupla `SEDES_PERU`.
  - Para una carrera: agrégala dentro de su facultad en `FACULTADES_CARRERAS`.
- El resto del sistema (menús, validaciones y estadísticas) la reconocerá automáticamente.

### Caso B: Agregar un nuevo cálculo académico (ej. un nuevo indicador o beca)
1. Escribe la lógica como **función pura** (sin modificar variables globales ni hacer `print`) en `sistema_universitario/funcional/calculos.py` o `reglas_peru.py`.
2. Si necesita acceder a estudiantes/matrículas, expón un método en `SistemaAcademico` (`sistema_universitario/servicios/gestion_academica.py`).
3. Muéstralo en la pantalla correspondiente dentro de `sistema_universitario/interfaz/menu.py`.
4. Agrega un test en `tests/test_sistema.py`.

### Caso C: Agregar un nuevo reporte estadístico con `pandas` y `numpy`
1. Crea un nuevo método dentro de la clase `AnalizadorAcademico` en `sistema_universitario/analisis/estadisticas.py` usando `self.df` o `self.df_evaluados`.
2. Conéctalo como una nueva opción dentro de `_submenu_rendimiento()` en `sistema_universitario/interfaz/menu.py`.
3. Usa `crear_tabla_estandar()` y `barra_horizontal()` de `estilos.py` para mantener el mismo diseño visual.

### Caso D: Agregar una nueva opción en el menú
1. Ubica el submenú correcto en `sistema_universitario/interfaz/menu.py` (`_submenu_matricula`, `_submenu_notas`, `_submenu_rendimiento` o `_menu_portal_estudiante`).
2. Agrega la tupla `("N", "Título", "Descripción")` en `renderizar_menu_panel(...)`.
3. Agrega `"N"` dentro de `choices=[...]` en `Prompt.ask(...)` y llama al nuevo método `_mi_nueva_vista()`.

---

## 4. ¿Qué cosas NO deben tocar ni hacer?

Para evitar errores difíciles de arreglar o conflictos en Git, **NO hagan lo siguiente**:

1. **NO quitar `frozen=True` de los dataclasses (`Curso`, `Evaluacion`, `Matricula`):**
   - Son inmutables a propósito (parte clave del paradigma funcional). Para cambiar una nota o retirar un curso, usen `.con_notas()`, `.con_evaluacion()` o `.como_retirada()`, nunca `matricula.ec = 15`.
2. **NO poner `print()` ni `input()` fuera de `sistema_universitario/interfaz/`:**
   - Los módulos `modelos/`, `funcional/`, `servicios/` y `analisis/` deben devolver datos (objetos, diccionarios o `DataFrame`), nunca pedir datos por teclado ni imprimir en pantalla.
3. **NO renombrar ni borrar columnas de los archivos CSV en `data/`:**
   - Nombres como `codigo_estudiante`, `codigo_curso`, `id_matricula`, `ec`, `ep`, `ef`, `sustitutorio`, `estado_matricula` son usados directamente por `RepositorioCSV` y `limpieza.py`. Si cambian un nombre de columna, el sistema fallará al cargar.
4. **NO reemplazar `redondear_nota_peru()` por `round()`:**
   - En Python `round(10.5)` da `10` (redondeo bancario), lo cual contradice el reglamento UTP.
5. **NO editar manualmente `data/matriculas_raw_demo.csv` para "limpiarlo":**
   - Ese archivo tiene anomalías intencionales (duplicados, notas `> 20` o `< 0`, `NSP` y espacios) para que la opción **5. Validación de Actas Académicas** demuestre la limpieza con `pandas` y `numpy`.
6. **NO subir a Git las carpetas `.venv/`, `.idea/`, `__pycache__/` ni `reportes/`:**
   - Ya están bloqueadas en `.gitignore`. Nunca forzarlas con `git add -f`.
7. **NO instalar librerías nuevas sin agregarlas a `requirements.txt`:**
   - Si alguien instala una librería extra y no la anota en `requirements.txt`, al resto del equipo le saldrá `ModuleNotFoundError`.

---

## 5. Flujo de trabajo recomendado con Git (para no pisarse cambios)

Antes de empezar a programar cada día, **siempre traigan la última versión**:

```powershell
git pull origin main
```

### Opción recomendada: trabajar cada integrante en su propia rama
```powershell
# 1. Crear una rama con tu nombre o tarea
git checkout -b feature/reporte-asistencia

# 2. Hacer tus cambios y probar todo (ver sección 6)

# 3. Guardar y subir tu rama
git add .
git commit -m "Agrega reporte de asistencia por curso"
git push origin feature/reporte-asistencia
```
Luego abren un **Pull Request** en GitHub para unirlo a `main` sin perder el trabajo de nadie.

*(Si trabajan directo en `main`, avisen por el grupo antes de subir y hagan `git pull origin main` antes de cada `git push`).*

---

## 6. Checklist obligatorio ANTES de hacer `git push`

Antes de subir cualquier cambio al repositorio, cada integrante debe verificar estos **3 puntos**:

1. **Correr las pruebas automatizadas** (deben pasar todas con `OK`):
   ```powershell
   .\.venv\Scripts\python.exe -m unittest discover -s tests -v
   ```
2. **Abrir el sistema y probar la opción que modificaste**:
   ```powershell
   .\.venv\Scripts\python.exe main.py
   ```
3. **Revisar qué archivos vas a subir** (confirmar que no haya archivos basura):
   ```powershell
   git status
   ```
