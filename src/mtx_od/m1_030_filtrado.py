#Aplicacion de filtros SQL para
#obtener una base limpia

import sqlite3

# --- CONFIGURACIÓN ---
db_nombre = 'BASE_VALIDACIONES_01.db'

# Conectarse a la base de datos
conn = sqlite3.connect(db_nombre)
cursor = conn.cursor()

# Obtener una lista de todas las tablas en la base de datos
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tablas = [tabla[0] for tabla in cursor.fetchall() if tabla[0].startswith('registros_validaciones')]

print("---")
print(f"Depurando un total de {len(tablas)} tablas.")
print("---")

# --- PROCESAMIENTO DE CADA TABLA ---
for tabla_nombre in tablas:
    print(f"Procesando tabla: {tabla_nombre}")

    # Paso 1: Eliminar la columna vacía
    try:
        cursor.execute(f'ALTER TABLE "{tabla_nombre}" DROP COLUMN "nan";')
        print(f"  > Columna 'nan' eliminada.")
    except sqlite3.OperationalError as e:
        print(f"  > La columna 'nan' no existe o ya fue eliminada. Ignorando: {e}")
    except Exception as e:
        print(f"  > Error inesperado al intentar eliminar columna: {e}")

    # Paso 2.01: Filtrar filas con 'PASS VIGILANTE'
    try:
        cursor.execute(f"DELETE FROM \"{tabla_nombre}\" WHERE \"Nombre del titulo\" = 'Pass Vigilante';")
        print(f"  > Filas con 'PASS VIGILANTE' eliminadas.")
    except Exception as e:
        print(f"  > Error al eliminar filas: {e}")

    # Paso 2.02: Filtrar filas con 'PASS VIGILANTE'
    try:
        cursor.execute(f"DELETE FROM \"{tabla_nombre}\" WHERE \"Nombre del titulo\" = 'Pass Discapacitado Severo';")
        print(f"  > Filas con 'PASS DISCAPACITADO SEVERO' eliminadas.")
    except Exception as e:
        print(f"  > Error al eliminar filas: {e}")

    # Paso 2.03: Filtrar filas con 'PASS VIGILANTE'
    try:
        cursor.execute(
            f"DELETE FROM \"{tabla_nombre}\" WHERE \"Nombre del titulo\" = 'Pass Agente Troncale';")
        print(f"  > Filas con 'PASS AGENTE TRONCALE' eliminadas.")
    except Exception as e:
        print(f"  > Error al eliminar filas: {e}")

        # Paso 2.04: Filtrar filas con 'PASS VIGILANTE'
    try:
        cursor.execute(
            f"DELETE FROM \"{tabla_nombre}\" WHERE \"Nombre del titulo\" = 'Pass Agente';")
        print(f"  > Filas con 'PASS AGENTE' eliminadas.")
    except Exception as e:
        print(f"  > Error al eliminar filas: {e}")

    # Paso 3: Filtrar filas con 'ALIMENTADOR'
    try:
        cursor.execute(f"DELETE FROM \"{tabla_nombre}\" WHERE \"Nombre de Linea\" = 'ALIMENTADOR';")
        print(f"  > Filas con 'ALIMENTADOR' eliminadas.")
    except Exception as e:
        print(f"  > Error al eliminar filas: {e}")

    # Paso 4: Filtrar filas con 'NARANJAL ALIMENTADOR'
    try:
        cursor.execute(f"DELETE FROM \"{tabla_nombre}\" WHERE \"Nombre Parada\" = 'NARANJAL ALIMENTADOR';")
        print(f"  > Filas con 'NARANJAL ALIMENTADOR' eliminadas.")
    except Exception as e:
        print(f"  > Error al eliminar filas: {e}")

# Confirmar los cambios
conn.commit()
conn.close()

print("---")
print("¡Limpieza y depuración de la base de datos completada!")
print("---")