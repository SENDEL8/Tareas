## Task Master - Gestor de Agenda por Línea de Comandos

`task_master.py` es una herramienta CLI escrita en Python para gestionar tu agenda diaria, evitando traslapes de horario y respetando prioridades entre tareas.

### Características principales

- **Atributos de cada tarea**:
  - **Fecha** (formato `DD/MM/AAAA`, por ejemplo `24/02/2026`)
  - **Nombre**
  - **Descripción** (texto libre, opcional)
  - **Prioridad** (1 a 5, donde **1 es crítico** y 5 es baja)
  - **Hora de inicio** (`HH:MM`, formato 24 horas)
  - **Hora de fin** (`HH:MM`, formato 24 horas)
  - **Categoría** (texto libre, ej. "Trabajo", "Personal")

- **Organización inteligente de agenda**:
  - Las tareas se organizan **por fecha** y, dentro de cada día, se resuelven traslapes según prioridad.
  - Si dos tareas se solapan en horario:
    - Gana la de **mayor prioridad** (número más bajo).
    - Si tienen la **misma prioridad**, se conserva la que se **registró primero**.
  - Los conflictos se registran como:
    - **descartada**: tarea nueva rechazada por otra de igual o mayor prioridad.
    - **desplazada**: tarea ya agendada que es reemplazada por una nueva de mayor prioridad.

- **Reporte de conflictos resueltos**:
  - Muestra qué tareas fueron descartadas o desplazadas, por cuál(es) y el motivo.

- **Persistencia**:
  - Todas las tareas se guardan en `tareas.json` en el mismo directorio para no perder la información entre ejecuciones.

- **Interfaz visual con `rich`**:
  - Tablas coloreadas en consola:
    - P1: rojo intenso.
    - P2: naranja.
    - P3: amarillo.
    - P4: verde medio.
    - P5: verde.

### Requisitos

- Python 3.8 o superior.
- Dependencias Python:
  - `rich` (se instala automáticamente con `requirements.txt`).

### Instalación

1. Abre una terminal en el directorio del proyecto, por ejemplo:

```bash
cd C:\Users\hp\Trabajos\TI
```

2. Instala las dependencias:

```bash
pip install -r requirements.txt
```

### Ejecución

Desde el directorio del proyecto:

```bash
python task_master.py
```

### Menú principal

Al ejecutar el script verás un menú interactivo:

- **[1] Agregar tarea**
  - Pide:
    - Fecha (`DD/MM/AAAA`).
    - Nombre de la tarea.
    - Descripción (opcional).
    - Prioridad (1 a 5).
    - Hora de inicio (`HH:MM`).
    - Hora de fin (`HH:MM`).
    - Categoría (opcional, por defecto "General").
  - Valida que la **hora de fin sea mayor que la de inicio**.
  - Guarda la tarea en `tareas.json`.

- **[2] Ver agenda optimizada (sin traslapes)**
  - Construye una agenda **por fecha**, eliminando o desplazando tareas para que **no haya traslapes en el mismo día**.
  - Respeta siempre la prioridad y el orden de registro.
  - Muestra:
    - Una tabla con la agenda final, sin conflictos.
    - Una tabla de **“Conflictos resueltos”** indicando:
      - Tipo (descartada / desplazada).
      - Tarea afectada.
      - Tareas ganadoras (con fecha y prioridad).
      - Motivo.

- **[3] Ver todas las tareas (incluyendo conflictos)**
  - Muestra todas las tareas tal como están guardadas en `tareas.json`, sin resolver traslapes.
  - Orden:
    - Fecha.
    - Prioridad.
    - Hora de inicio.
    - Orden de creación.

- **[4] Limpiar agenda**
  - Pide confirmación.
  - Si aceptas, elimina todas las tareas guardadas (borra `tareas.json`).

- **[5] Salir**
  - Cierra el programa.

### Notas
 
- Si ya tenías tareas guardadas de una versión anterior:
  - Sin fecha, al cargar se les asignará automáticamente la **fecha actual** en formato `DD/MM/AAAA`.
  - Con fecha en formato antiguo `AAAA-MM-DD`, el sistema la seguirá entendiendo y la mostrará normalizada como `DD/MM/AAAA`.
- El sistema está pensado para gestionar una agenda **diaria por fecha**, no para tareas recurrentes. Las tareas recurrentes se pueden ingresar como varias tareas en diferentes fechas.

