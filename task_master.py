import json
import os
from datetime import datetime
from typing import List, Dict, Tuple

from rich.console import Console
from rich.table import Table
from rich.prompt import Prompt


ARCHIVO_TAREAS = "tareas.json"
FORMATO_HORA = "%H:%M"
FORMATO_FECHA = "%d/%m/%Y"  # DD/MM/AAAA

console = Console()


def cargar_tareas() -> List[Dict]:
    """Carga las tareas desde el archivo JSON. Si no existe, retorna una lista vacía."""
    if not os.path.exists(ARCHIVO_TAREAS):
        return []
    try:
        with open(ARCHIVO_TAREAS, "r", encoding="utf-8") as f:
            data = json.load(f)
            # Aseguramos que siempre sea una lista
            if not isinstance(data, list):
                return []
            # Compatibilidad hacia atrás: si no hay fecha, asignamos la fecha actual en formato DD/MM/AAAA
            hoy = datetime.now().strftime(FORMATO_FECHA)
            for t in data:
                if isinstance(t, dict) and "fecha" not in t:
                    t["fecha"] = hoy
            return data
    except (json.JSONDecodeError, OSError):
        # Si el archivo está corrupto, empezamos desde cero
        return []


def guardar_tareas(tareas: List[Dict]) -> None:
    """Guarda la lista de tareas en el archivo JSON."""
    with open(ARCHIVO_TAREAS, "w", encoding="utf-8") as f:
        json.dump(tareas, f, ensure_ascii=False, indent=2)


def parsear_hora(texto: str) -> datetime:
    """Convierte una cadena HH:MM en un objeto datetime (solo se usa la hora)."""
    return datetime.strptime(texto, FORMATO_HORA)


def minutos_desde_medianoche(texto: str) -> int:
    """Devuelve los minutos desde las 00:00 para facilitar comparaciones de rangos."""
    dt = parsear_hora(texto)
    return dt.hour * 60 + dt.minute


def parsear_fecha(texto: str) -> datetime:
    """
    Convierte una cadena de fecha en un objeto datetime.

    Soporta el formato actual DD/MM/AAAA y, por compatibilidad,
    el formato antiguo AAAA-MM-DD.
    """
    for formato in (FORMATO_FECHA, "%Y-%m-%d"):
        try:
            return datetime.strptime(texto, formato)
        except (ValueError, TypeError):
            continue
    # Si falla todo, devolvemos la fecha actual para no romper el flujo.
    return datetime.now()


def validar_rango_horas(hora_inicio: str, hora_fin: str) -> bool:
    """Valida que el rango horario tenga sentido (fin > inicio)."""
    try:
        inicio_min = minutos_desde_medianoche(hora_inicio)
        fin_min = minutos_desde_medianoche(hora_fin)
    except ValueError:
        return False
    return fin_min > inicio_min


def solicitar_hora(mensaje: str) -> str:
    """Solicita una hora válida en formato HH:MM."""
    while True:
        texto = Prompt.ask(mensaje).strip()
        try:
            parsear_hora(texto)
            return texto
        except ValueError:
            console.print("[red]Formato inválido.[/red] Usa HH:MM en formato 24 horas.")


def solicitar_fecha(mensaje: str = "Fecha de la tarea (DD/MM/AAAA)") -> str:
    """Solicita una fecha válida en formato DD/MM/AAAA."""
    while True:
        texto = Prompt.ask(mensaje).strip()
        try:
            parsear_fecha(texto)
            return texto
        except ValueError:
            console.print(
                "[red]Formato de fecha inválido.[/red] Usa DD/MM/AAAA, por ejemplo 24/02/2026."
            )


def solicitar_prioridad() -> int:
    """Solicita una prioridad entre 1 y 5 (1 es la más alta)."""
    while True:
        valor = Prompt.ask("Prioridad [1=Crítica ... 5=Baja]").strip()
        if not valor.isdigit():
            console.print("[red]La prioridad debe ser un número entre 1 y 5.[/red]")
            continue
        prioridad = int(valor)
        if 1 <= prioridad <= 5:
            return prioridad
        console.print("[red]La prioridad debe estar entre 1 y 5.[/red]")


def generar_nuevo_id(tareas: List[Dict]) -> int:
    """Genera un nuevo ID incremental basado en las tareas existentes."""
    if not tareas:
        return 1
    return max(t.get("id", 0) for t in tareas) + 1


def agregar_tarea(tareas: List[Dict]) -> None:
    """Solicita datos al usuario, valida y agrega una nueva tarea a la lista."""
    console.print("\n[bold cyan]=== Agregar nueva tarea ===[/bold cyan]")
    fecha = solicitar_fecha()
    nombre = Prompt.ask("Nombre de la tarea").strip()
    while not nombre:
        console.print("[red]El nombre no puede estar vacío.[/red]")
        nombre = Prompt.ask("Nombre de la tarea").strip()

    descripcion = Prompt.ask("Descripción (opcional)", default="").strip()

    prioridad = solicitar_prioridad()

    while True:
        hora_inicio = solicitar_hora("Hora de inicio (HH:MM)")
        hora_fin = solicitar_hora("Hora de fin (HH:MM)")
        if validar_rango_horas(hora_inicio, hora_fin):
            break
        console.print(
            "[red]La hora de fin debe ser mayor que la de inicio y ambos en formato HH:MM.[/red]"
        )

    categoria = Prompt.ask("Categoría (opcional)", default="General").strip() or "General"

    nueva_tarea = {
        "id": generar_nuevo_id(tareas),
        "fecha": fecha,
        "nombre": nombre,
        "descripcion": descripcion,
        "prioridad": prioridad,
        "hora_inicio": hora_inicio,
        "hora_fin": hora_fin,
        "categoria": categoria,
        # Se usa para resolver empates: primero registrado = menor timestamp
        "creada_en": datetime.now().isoformat(timespec="seconds"),
    }

    tareas.append(nueva_tarea)
    guardar_tareas(tareas)
    console.print("[green]Tarea agregada correctamente.[/green]\n")


def se_solapan(t1: Dict, t2: Dict) -> bool:
    """Determina si dos tareas se solapan en el tiempo."""
    inicio1 = minutos_desde_medianoche(t1["hora_inicio"])
    fin1 = minutos_desde_medianoche(t1["hora_fin"])
    inicio2 = minutos_desde_medianoche(t2["hora_inicio"])
    fin2 = minutos_desde_medianoche(t2["hora_fin"])
    # Solape clásico de intervalos [inicio, fin)
    return inicio1 < fin2 and inicio2 < fin1


def optimizar_agenda(
    tareas: List[Dict],
) -> Tuple[List[Dict], List[Dict]]:
    """
    Construye una lista de tareas sin traslapes respetando prioridades.

    Regresa:
        - lista de tareas seleccionadas (sin conflictos),
        - lista de conflictos resueltos para reporte.
    """
    # Agrupamos por fecha: los solapes solo se resuelven entre tareas del mismo día.
    tareas_por_fecha: Dict[str, List[Dict]] = {}
    for t in tareas:
        fecha_str = t.get("fecha")
        fecha_dt = parsear_fecha(fecha_str) if fecha_str else datetime.now()
        fecha_normalizada = fecha_dt.strftime(FORMATO_FECHA)
        t["fecha"] = fecha_normalizada
        tareas_por_fecha.setdefault(fecha_normalizada, []).append(t)

    agenda_global: List[Dict] = []
    conflictos_global: List[Dict] = []

    for fecha, lista in sorted(
        tareas_por_fecha.items(), key=lambda kv: parsear_fecha(kv[0])
    ):
        # Ordenamos por orden de registro para poder aplicar la regla:
        # "Si misma prioridad, se conserva la que se registró primero".
        tareas_ordenadas = sorted(lista, key=lambda t: t.get("creada_en", ""))

        agenda: List[Dict] = []
        conflictos: List[Dict] = []

        for tarea in tareas_ordenadas:
            conflictos_con_actual = [t for t in agenda if se_solapan(t, tarea)]

            if not conflictos_con_actual:
                agenda.append(tarea)
                continue

            prioridad_actual = tarea["prioridad"]
            mejores_que_actual = [
                t for t in conflictos_con_actual if t["prioridad"] < prioridad_actual
            ]
            peores_que_actual = [
                t for t in conflictos_con_actual if t["prioridad"] > prioridad_actual
            ]
            mismas_que_actual = [
                t for t in conflictos_con_actual if t["prioridad"] == prioridad_actual
            ]

            # Si hay alguna tarea de mayor prioridad ya agendada, la nueva se descarta.
            if mejores_que_actual or mismas_que_actual:
                conflictos.append(
                    {
                        "tipo": "descartada",
                        "tarea_afectada": tarea,
                        "ganadoras": mejores_que_actual + mismas_que_actual,
                        "motivo": "Conflicto de horario con tareas iguales o de mayor prioridad",
                    }
                )
                continue

            # No hay ninguna de mayor ni igual prioridad; la nueva desplaza a todas las de menor prioridad.
            for t_perdida in peores_que_actual:
                agenda.remove(t_perdida)
                conflictos.append(
                    {
                        "tipo": "desplazada",
                        "tarea_afectada": t_perdida,
                        "ganadoras": [tarea],
                        "motivo": "Reemplazada por tarea de mayor prioridad",
                    }
                )

            agenda.append(tarea)

        agenda_global.extend(agenda)
        conflictos_global.extend(conflictos)

    # Orden visual final: por fecha, luego por prioridad y hora de inicio
    agenda_ordenada = sorted(
        agenda_global,
        key=lambda t: (
            parsear_fecha(t.get("fecha", "")),
            t["prioridad"],
            minutos_desde_medianoche(t["hora_inicio"]),
        ),
    )
    return agenda_ordenada, conflictos_global


def color_por_prioridad(prioridad: int) -> str:
    """Asigna un color por prioridad para las filas de la tabla."""
    if prioridad == 1:
        return "bold red"
    if prioridad == 2:
        return "orange1"
    if prioridad == 3:
        return "yellow1"
    if prioridad == 4:
        return "green3"
    return "green"


def crear_tabla_tareas(titulo: str, tareas: List[Dict]) -> Table:
    """Crea una tabla rica con las tareas proporcionadas."""
    table = Table(title=titulo, show_lines=True)
    table.add_column("ID", justify="right", style="cyan", no_wrap=True)
    table.add_column("Fecha", justify="center", style="white")
    table.add_column("Nombre", style="white")
    table.add_column("Descripción", style="white")
    table.add_column("Prioridad", justify="center", style="magenta")
    table.add_column("Inicio", justify="center", style="white")
    table.add_column("Fin", justify="center", style="white")
    table.add_column("Categoría", style="white")

    for t in tareas:
        estilo = color_por_prioridad(t["prioridad"])
        table.add_row(
            str(t.get("id", "")),
            t.get("fecha", ""),
            t.get("nombre", ""),
            t.get("descripcion", ""),
            str(t.get("prioridad", "")),
            t.get("hora_inicio", ""),
            t.get("hora_fin", ""),
            t.get("categoria", ""),
            style=estilo,
        )

    return table


def mostrar_agenda_optimizada(tareas: List[Dict]) -> None:
    """Muestra la agenda optimizada y el reporte de conflictos resueltos."""
    console.print("\n[bold cyan]=== Agenda optimizada (sin traslapes) ===[/bold cyan]")

    if not tareas:
        console.print("[yellow]No hay tareas registradas.[/yellow]\n")
        return

    agenda, conflictos = optimizar_agenda(tareas)

    if not agenda:
        console.print("[yellow]Ninguna tarea pudo ser agendada por conflictos de prioridad.[/yellow]")
    else:
        tabla_agenda = crear_tabla_tareas("Agenda optimizada", agenda)
        console.print(tabla_agenda)

    console.print("\n[bold cyan]=== Conflictos resueltos ===[/bold cyan]")
    if not conflictos:
        console.print("[green]No se detectaron conflictos de horario.[/green]\n")
        return

    tabla_conflictos = Table(title="Conflictos resueltos", show_lines=True)
    tabla_conflictos.add_column("Tipo", style="magenta")
    tabla_conflictos.add_column("Tarea afectada", style="red")
    tabla_conflictos.add_column("Tareas ganadoras", style="green")
    tabla_conflictos.add_column("Motivo", style="white")

    for c in conflictos:
        tarea_afectada = c["tarea_afectada"]
        ganadoras = c.get("ganadoras", [])
        nombres_ganadoras = ", ".join(
            f'{g.get("nombre", "")} [{g.get("fecha", "")}] (P{g.get("prioridad", "")})'
            for g in ganadoras
        ) or "-"

        tabla_conflictos.add_row(
            c.get("tipo", ""),
            f'{tarea_afectada.get("nombre", "")} [{tarea_afectada.get("fecha", "")}] (P{tarea_afectada.get("prioridad", "")})',
            nombres_ganadoras,
            c.get("motivo", ""),
        )

    console.print(tabla_conflictos)
    console.print()


def mostrar_todas_las_tareas(tareas: List[Dict]) -> None:
    """Muestra todas las tareas registradas, sin resolver conflictos."""
    console.print("\n[bold cyan]=== Todas las tareas (sin optimizar) ===[/bold cyan]")
    if not tareas:
        console.print("[yellow]No hay tareas registradas.[/yellow]\n")
        return

    tareas_ordenadas = sorted(
        tareas,
        key=lambda t: (
            parsear_fecha(t.get("fecha", "")),
            t["prioridad"],
            minutos_desde_medianoche(t["hora_inicio"]),
            t.get("creada_en", ""),
        ),
    )

    tabla = crear_tabla_tareas("Todas las tareas", tareas_ordenadas)
    console.print(tabla)
    console.print()


def limpiar_agenda() -> List[Dict]:
    """Elimina todas las tareas después de confirmación."""
    console.print(
        "\n[bold red]Esta acción eliminará todas las tareas guardadas.[/bold red]"
    )
    respuesta = Prompt.ask("¿Seguro que deseas continuar? (s/n)", default="n").strip().lower()
    if respuesta == "s":
        if os.path.exists(ARCHIVO_TAREAS):
            try:
                os.remove(ARCHIVO_TAREAS)
            except OSError:
                # Si falla el borrado, simplemente sobreescribimos luego al guardar
                pass
        console.print("[green]Agenda limpiada correctamente.[/green]\n")
        return []

    console.print("[yellow]Operación cancelada. La agenda no se modificó.[/yellow]\n")
    return cargar_tareas()


def mostrar_menu() -> None:
    """Imprime el menú principal."""
    console.print("\n[bold blue]=== TASK MASTER - Gestor de Agenda CLI ===[/bold blue]")
    console.print("[bold white][1][/bold white] Agregar tarea")
    console.print("[bold white][2][/bold white] Ver agenda optimizada (sin traslapes)")
    console.print("[bold white][3][/bold white] Ver todas las tareas (incluyendo conflictos)")
    console.print("[bold white][4][/bold white] Limpiar agenda")
    console.print("[bold white][5][/bold white] Salir")


def bucle_principal() -> None:
    """Bucle principal del programa que gestiona el menú y las acciones."""
    tareas = cargar_tareas()

    while True:
        mostrar_menu()
        opcion = Prompt.ask("\nSelecciona una opción", default="2").strip()

        if opcion == "1":
            tareas = cargar_tareas()
            agregar_tarea(tareas)
            tareas = cargar_tareas()
        elif opcion == "2":
            tareas = cargar_tareas()
            mostrar_agenda_optimizada(tareas)
        elif opcion == "3":
            tareas = cargar_tareas()
            mostrar_todas_las_tareas(tareas)
        elif opcion == "4":
            tareas = limpiar_agenda()
        elif opcion == "5":
            console.print("\n[bold green]Saliendo de Task Master. ¡Hasta luego![/bold green]\n")
            break
        else:
            console.print("[red]Opción no válida. Intenta de nuevo.[/red]\n")


if __name__ == "__main__":
    try:
        bucle_principal()
    except KeyboardInterrupt:
        console.print("\n[bold yellow]\nEjecución interrumpida por el usuario.[/bold yellow]")
